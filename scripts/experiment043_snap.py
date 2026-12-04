"""E043: one frozen low-rank EVA factor, matched rounding trajectories only."""
from __future__ import annotations
import argparse, hashlib, json, math, os, platform, shutil, time, urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import numpy as np
import h5py
import psutil
from scipy import sparse
from scipy.io import loadmat
from threadpoolctl import threadpool_limits
import experiment042_eva as eva_numba
from experiment042_eva import load_eva_factor
import experiment033_raw_hyperplane_sweep as e33
import experiment038_patience300 as e38
from experiment038_prepared_sweep import prepare
from experiment042_snap_trace import trace
METHODS=("gw","random-sweep","kmeansnm","centroid-sweep")
CONFIG=Path("configs/experiment043-snap.json")
PROTOCOL="snap-recommended-rank-v1"
STARTS=48
WORKERS=24

def read(p): return json.loads(Path(p).read_text(encoding="utf8"))
def digest(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(8*2**20),b""):h.update(b)
    return h.hexdigest()
def identity():
    files=[CONFIG,*[Path("scripts")/f for f in ("experiment043_snap.py","experiment042_snap_trace.py","experiment042_eva.py","experiment038_prepared_sweep.py","experiment036_inertia_guided.py","experiment038_patience300.py","experiment033_raw_hyperplane_sweep.py")],Path("src/maxkcut/eva_numba.py"),Path("src/maxkcut/eva.py"),Path("src/maxkcut/eva_direct_rounding.py"),Path("src/maxkcut/objective.py"),Path("src/maxkcut/io.py")]
    return dict(protocol=PROTOCOL,sources={str(p.as_posix()):e33.source_sha(p) for p in files},numpy=np.__version__,python=platform.python_version(),machine=platform.node())

def graph_spec(name):
    return next(x for x in read(CONFIG)["graphs"] if x["name"]==name)

def check_space(p):
    if shutil.disk_usage(p).free<20*2**30: raise RuntimeError("Less than 20 GiB free; preserve checkpoints and stop.")

def chunked_objective(a,y):
    # Exact algebra, bounded memory: no |E| x rank temporary for whole graph.
    result=0.
    for start in range(0,a.shape[0],8192):
        end=min(start+8192,a.shape[0])
        block=a[start:end].tocoo()
        ii=block.row+start; jj=block.col
        for off in range(0,len(ii),8192):
            sl=slice(off,off+8192)
            i,j,w=ii[sl],jj[sl],block.data[sl]
            mask=i<j
            i,j,w=i[mask],j[mask],w[mask]
            result+=float(.5*np.dot(w,1.-np.einsum("ij,ij->i",y[i],y[j])))
    return result

def load_mat_adjacency(path):
    """Read SuiteSparse Problem.A without ever creating a dense adjacency."""
    try:
        problem=loadmat(path,variable_names=["Problem"],simplify_cells=True)["Problem"]
        if not sparse.issparse(problem["A"]):
            raise ValueError("Expected sparse Problem.A")
        return sparse.csr_matrix(problem["A"],dtype=np.float64)
    except NotImplementedError:
        if not h5py.is_hdf5(path):raise
    with h5py.File(path,"r") as f:
        def deref(obj):
            if isinstance(obj,h5py.Dataset) and h5py.check_dtype(ref=obj.dtype) is not None:
                if obj.size!=1:raise ValueError("Expected scalar MATLAB struct reference")
                return f[obj[()].reshape(-1)[0]] if obj.shape else f[obj[()]]
            return obj
        problem=deref(f["Problem"])
        a=deref(problem["A"])
        if not isinstance(a,h5py.Group) or "MATLAB_sparse" not in a.attrs:
            raise ValueError("Expected MATLAB sparse CSC group for Problem.A")
        nrows=int(np.asarray(a.attrs["MATLAB_sparse"]).item())
        ptr=np.asarray(a["jc"],dtype=np.int64).reshape(-1)
        if nrows<0 or not len(ptr) or ptr[0]!=0 or np.any(ptr[1:]<ptr[:-1]):
            raise ValueError("Invalid MATLAB sparse column pointers")
        nnz=int(ptr[-1])
        if a["ir"].size!=nnz or a["data"].size!=nnz:
            raise ValueError("Invalid MATLAB sparse payload length")
        rows=np.asarray(a["ir"],dtype=np.int64).reshape(-1)
        data=np.asarray(a["data"]).reshape(-1)
        if data.dtype.kind not in "biuf" or np.any(rows<0) or np.any(rows>=nrows):
            raise ValueError("Invalid real MATLAB sparse adjacency")
        csc=sparse.csc_matrix((data.astype(np.float64,copy=False),rows,ptr),
                              shape=(nrows,len(ptr)-1))
        return csc.tocsr()

def fetch_graph(spec,folder):
    p=folder/"source.mat"; g=folder/"graph.npz"; m=folder/"graph.json"
    if m.exists():
        meta=read(m)
        assert meta["spec"]==spec and digest(g)==meta["csr_file_sha256"] and digest(p)==meta["source_sha256"]
        return sparse.load_npz(g),meta
    check_space(folder)
    if not p.exists():
        urls=[spec["download"],"https://sparse-files.engr.tamu.edu/mat/"+spec["group"]+"/"+spec["matrix"]+".mat","https://sparse.tamu.edu/mat/"+spec["group"]+"/"+spec["matrix"]+".mat"]
        for url in urls:
            try:
                print("Downloading",url,flush=True)
                with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"maxkcut-research/1.0"}),timeout=120) as src, p.with_suffix(".part").open("wb") as out:
                    shutil.copyfileobj(src,out,length=8*2**20)
                # Reject HTML/error pages before renaming.
                with p.with_suffix(".part").open("rb") as f:
                    if not f.read(128).startswith(b"MATLAB"):raise ValueError("Not a MATLAB file")
                os.replace(p.with_suffix(".part"),p); break
            except Exception as exc:
                print("Download failed",repr(exc),flush=True)
        else: raise RuntimeError("No valid SuiteSparse download")
    a=load_mat_adjacency(p)
    a.sum_duplicates();a.eliminate_zeros();a.sort_indices()
    assert a.shape==(spec["n"],spec["n"]) and a.nnz==2*spec["m"]
    assert np.all(a.data==1) and not np.any(a.diagonal()) and (a-a.T).nnz==0
    sparse.save_npz(g.with_name("graph.tmp.npz"),a);os.replace(g.with_name("graph.tmp.npz"),g)
    meta=dict(spec=spec,source_sha256=digest(p),csr_file_sha256=digest(g),source_file=p.name,csr_file=g.name)
    e38.write_json(m,meta);return a,meta

def recommended_rank(n):
    # Exact integer ceiling of sqrt(2(n+1)), without floating rounding.
    x=2*(int(n)+1);p=math.isqrt(x)
    return p+int(p*p<x)

def factor_bytes(spec,cfg):
    assert cfg["rank_rule"]=="ceil_sqrt_2_n_plus_1"
    return int(spec["n"])*recommended_rank(spec["n"])*8

def resource_plan(spec,cfg,available,free):
    size=factor_bytes(spec,cfg)
    ram=int(1.15*size)+256*spec["n"]+160*spec["m"]+2*2**30
    disk=2*size+20*2**30
    return dict(rank=recommended_rank(spec['n']),factor_bytes=size,required_ram=ram,required_free_disk=disk,
                available_ram=available,free_disk=free,
                ram_ok=ram<=.80*available,disk_ok=disk<=free)

def reuse_graph_files(spec,folder,root):
    old=root.parent.parent/"experiment041"/"snap-rounding-v1"/spec["name"]
    names=("source.mat","graph.npz","graph.json")
    if not all((old/name).is_file() for name in names):return
    meta=read(old/"graph.json")
    assert meta["spec"]==spec and digest(old/"source.mat")==meta["source_sha256"] and digest(old/"graph.npz")==meta["csr_file_sha256"]
    for name in names:
        dest=folder/name
        if not dest.exists():
            try:os.link(old/name,dest)
            except OSError:
                tmp=dest.with_suffix(".copying");shutil.copyfile(old/name,tmp);os.replace(tmp,dest)
        assert digest(dest)==digest(old/name)

def preflight(root):
    cfg=read(CONFIG)
    for spec in cfg["graphs"]:
        print(spec["name"],json.dumps(resource_plan(spec,cfg,psutil.virtual_memory().available,shutil.disk_usage(root).free)),flush=True)


def factor(name,root):
    folder=root/name;folder.mkdir(parents=True,exist_ok=True);check_space(folder)
    spec=graph_spec(name);cfg=read(CONFIG);rank=recommended_rank(spec["n"])
    with threadpool_limits(limits=1):
        f=folder/"eva.npz"; yfile=folder/"factor.npy"; meta=folder/"factor.json"
        if not meta.exists():
            plan=resource_plan(spec,cfg,psutil.virtual_memory().available,shutil.disk_usage(folder).free)
            print("Recommended-rank resource guard",name,json.dumps(plan),flush=True)
            if not plan["ram_ok"] or not plan["disk_ok"]:raise RuntimeError("Insufficient VM resources for recommended rank; no rank reduction or remote fallback")
        reuse_graph_files(spec,folder,root)
        a,graph=fetch_graph(spec,folder)
        if meta.exists():
            saved=read(meta)
            current=identity()
            assert saved["rank"]==rank and saved["identity"]==current and saved["graph"]==graph and digest(f)==saved["checkpoint_sha256"] and digest(yfile)==saved["factor_sha256"]
            print("Verified cached recommended-rank factor",name,flush=True);return
        eva_numba.vector_objective=chunked_objective
        def on_sweep(state):
            with (folder/"eva-sweeps.jsonl").open("a",encoding="utf8") as log:log.write(json.dumps(state)+"\n")
            if state["sweeps"]%cfg["eva_checkpoint_every"]==0:
                print(name,"EVA",state["sweeps"],state["objective"],state["elapsed_seconds"],flush=True)
                check_space(folder)
        y,state=eva_numba.solve_eva_numba(a,rank=rank,seed=cfg["eva_seed"],
            tolerance=1e-3,max_sweeps=10000,checkpoint_path=f,
            checkpoint_every=cfg["eva_checkpoint_every"],on_sweep=on_sweep,
            time_target_seconds=cfg["eva_time_target_seconds"])
        # A low-rank primal objective is not a certified SDP upper bound.
        assert np.isclose(chunked_objective(a,y),state["objective"],rtol=1e-8,atol=1e-5)
        assert y.shape==(spec["n"],rank)
        np.save(yfile.with_name("factor.tmp.npy"),y);os.replace(yfile.with_name("factor.tmp.npy"),yfile)
        e38.write_json(meta,dict(identity=identity(),graph=graph,checkpoint_sha256=digest(f),factor_sha256=digest(yfile),eva=state,rank=rank,stop="converged" if state["converged"] else ("sweep_limit" if state["sweeps"]>=10000 else "checkpoint_after_time_target")))
        print("Frozen factor",name,state["sweeps"],state["objective"],flush=True)

def rngs(name,s):
    ix=[x["name"] for x in read(CONFIG)["graphs"]].index(name)
    return (np.random.default_rng(np.random.SeedSequence([2026,41,ix,s,k])) for k in (0,1))

def independent_score(a,x):
    # Separate traversal of original CSR rows, not edge_arrays/cut_weight.
    ans=0
    for lo in range(0,len(x),16384):
        hi=min(lo+16384,len(x));b=a[lo:hi].tocoo()
        ans+=int(np.count_nonzero((b.row+lo<b.col)&(x[b.row+lo]!=x[b.col])))
    return ans

def audit(d,a,c):
    cuts,w,p,iv=(d[k] for k in ("cut","wall_ns","cpu_ns","intervals"))
    assert len(cuts)==len(w)==len(p)==len(iv) and cuts[0]==c and w[0]==p[0]==0
    assert np.isfinite(cuts).all() and (np.diff(w)>=0).all() and (np.diff(p)>=0).all() and (iv>=1).all()
    assert (cuts>=0).all() and (cuts<=a.nnz//2).all()
    rid=d["record_idx"];expected=np.flatnonzero(np.r_[True,np.diff(np.maximum.accumulate(cuts))>e38.EPS])
    np.testing.assert_array_equal(rid,expected)
    assert len(rid)==len(d["record_labels"])
    for j,x in zip(rid,d["record_labels"]):
        assert independent_score(a,np.unpackbits(x)[:a.shape[0]])==cuts[j]
    reason=str(d["reason"])
    if reason=="patience":assert len(cuts)-1-rid[-1]>=100
    elif reason=="time_limit":assert w[-1]>=10_000_000_000
    elif reason=="iteration_limit":assert len(cuts)-1>=2000
    elif reason=="certified_optimum":assert cuts.max()==a.nnz//2
    else:assert reason=="stable"
    assert int(d["actual_wall_ns"])>=w[-1] and int(d["actual_cpu_ns"])>=p[-1]

def start_job(args):
    name,s,root,out,ident,factor_meta=args
    folder=root/name; dest=folder/"starts"/f"{s:02d}";dest.mkdir(parents=True,exist_ok=True)
    with threadpool_limits(limits=1):
        a=sparse.load_npz(folder/"graph.npz")
        y=np.load(folder/"factor.npy",mmap_mode="r")
        prepared=prepare(a); e33.warmup()
        rows=[]
        for k0 in np.roll(np.arange(4),-(s%4)):
            k=int(k0);method=METHODS[k]
            kr,rng=rngs(name,s);r=-e33.unit(kr.standard_normal((2,y.shape[1]))[0]);x=(y@r>0).astype(np.uint8);c=e33.score(prepared[1],x)
            f=dest/f"{method}.npz";m=f.with_suffix(".json")
            key=dict(identity=ident,graph=name,start=s,method=method,factor_sha256=factor_meta["factor_sha256"],graph_sha256=factor_meta["graph"]["csr_file_sha256"])
            if m.exists():
                saved=read(m);assert saved["key"]==key and saved["sha256"]==digest(f)
                with np.load(f,allow_pickle=False) as z:d={key:z[key] for key in z.files}
                audit(d,a,c)
            else:
                check_space(folder)
                # Same graph warmup outside both clocks; use separate RNGs.
                wk,wr=rngs(name,s);wk.standard_normal((2,y.shape[1]))
                trace(a,y,r,x,c,wk,wr,k,prepared,certified=a.nnz//2,test_steps=1)
                d=trace(a,y,r,x,c,kr,rng,k,prepared,certified=a.nnz//2)
                audit(d,a,c)
                assert str(d["reason"])!="stable" or k==2
                e38.write_npz(f,d);e38.write_json(m,dict(key=key,sha256=digest(f)))
            cuts=d["cut"];w=d["wall_ns"];p=d["cpu_ns"];rid=d["record_idx"]
            # Publish exact incumbent step path plus the final attempt and first attempt.
            idx=np.unique(np.r_[0,min(1,len(cuts)-1),rid,len(cuts)-1])
            cp=out/f"{name}-{s:02d}-{method}.npz"
            e38.write_npz(cp,dict(cut=np.maximum.accumulate(cuts)[idx],attempt=idx,wall_ns=w[idx],cpu_ns=p[idx]))
            row=dict(graph=name,start=s,method=method,n=a.shape[0],m=a.nnz//2,reference=factor_meta["graph"]["spec"]["reference"],initial_cut=float(c),best_cut=float(cuts.max()),attempts=len(cuts)-1,intervals=int(d["intervals"][1:].sum()),last_improvement=int(rid[-1]),wall_seconds=float(d["actual_wall_ns"])/1e9,cpu_seconds=float(d["actual_cpu_ns"])/1e9,reason=str(d["reason"]),path=cp.name,sha256=digest(cp),raw_path=f.relative_to(root).as_posix(),raw_sha256=digest(f),raw_metadata_sha256=digest(m),factor_sha256=factor_meta["factor_sha256"])
            rows.append(row);del d
            print(name,s,method,row["attempts"],row["best_cut"],row["reason"],flush=True)
        return rows

def search(name,root,out,shard):
    folder=root/name;out.mkdir(parents=True,exist_ok=True);check_space(folder)
    meta=read(folder/"factor.json");ident=identity()
    assert meta["identity"]==ident and digest(folder/"factor.npy")==meta["factor_sha256"] and digest(folder/"graph.npz")==meta["graph"]["csr_file_sha256"]
    spec=graph_spec(name)
    # Peak RAM includes private CSR copies, projection arrays, centroid subsets and record buffers.
    cfg=read(CONFIG)
    assert meta["rank"]==recommended_rank(spec["n"])
    estimate=256*spec["n"]+160*spec["m"]+1024*2**20
    available=psutil.virtual_memory().available
    remaining=int(.80*available)-factor_bytes(spec,cfg)
    if remaining<estimate:raise MemoryError("Not enough RAM for the fixed-rank mmap and one worker")
    workers=min(WORKERS,os.cpu_count() or 1,max(1,remaining//estimate))
    print("RAM-aware workers",workers,"requested",WORKERS,"available bytes",available,"estimated per worker",estimate,flush=True)
    rows=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        tasks=[pool.submit(start_job,(name,s,root,out,ident,meta)) for s in range(shard*24,(shard+1)*24)]
        for task in as_completed(tasks):rows.extend(task.result())
    assert len(rows)==24*4 and len({(r["start"],r["method"]) for r in rows})==len(rows)
    e38.write_json(out/"manifest.json",dict(identity=ident,graph=name,shard=shard,workers=workers,requested_workers=WORKERS,archive_root=str(root.resolve()),factor=meta,records=rows))

def test_mat_loaders():
    from tempfile import TemporaryDirectory
    from scipy.io import savemat
    # Deliberately nonsymmetric rectangular CSC: catches transpose errors.
    expected=sparse.csc_matrix(([1.,2.,3.],([0,2,1],[1,1,3])),shape=(3,4))
    with TemporaryDirectory() as td:
        root=Path(td)
        v5=root/"v5.mat";savemat(v5,{"Problem":{"A":expected}})
        for indirect in (False,True):
            v73=root/f"v73-{indirect}.mat"
            with h5py.File(v73,"w",userblock_size=512) as f:
                problem=f.create_group("Problem")
                group=f.create_group("#refs#/A") if indirect else problem.create_group("A")
                group.attrs["MATLAB_sparse"]=np.uint64(expected.shape[0])
                for key,values in (("ir",expected.indices),("jc",expected.indptr),("data",expected.data)):
                    group.create_dataset(key,data=values.reshape(-1,1))
                if indirect:
                    ref=problem.create_dataset("A",shape=(1,1),dtype=h5py.ref_dtype)
                    ref[0,0]=group.ref
            # MATLAB v7.3 header in the HDF5 user block; h5py signature at 512.
            with v73.open("r+b") as f:
                f.write(b"MATLAB 7.3 MAT-file".ljust(116,b" ")+b"\x00"*8+b"\x00\x02IM")
            for path in (v5,v73):
                actual=load_mat_adjacency(path)
                assert sparse.isspmatrix_csr(actual) and actual.shape==expected.shape
                assert (actual!=expected).nnz==0
    print("PASS sparse MATLAB v5/v7.3 formats",flush=True)

def test():
    test_mat_loaders()
    from maxkcut.eva import vector_objective
    from experiment038_budget100s import test as original_test
    original_test()
    rng=np.random.default_rng(41);a=sparse.csr_matrix(np.ones((9,9))-np.eye(9))
    y=rng.normal(size=(9,4));y/=np.linalg.norm(y,axis=1)[:,None]
    assert np.isclose(chunked_objective(a,y),vector_objective(a,y))
    r=e33.unit(rng.normal(size=4));x=(y@r>0).astype(np.uint8);prepared=prepare(a);c=e33.score(prepared[1],x)
    for k in range(4):
        d=trace(a,y,r,x,c,np.random.default_rng(1),np.random.default_rng(2),k,prepared,budget_ns=1,max_steps=4,patience=2)
        assert str(d["reason"]) in ("time_limit","stable")
        assert len(d["cut"])-1==1
        assert independent_score(a,x)==c
    for k in (0,1,3):
        for cap,p,expected in ((1,100,"iteration_limit"),(100,1,"patience")):
            result=trace(a,y,r,x,c,np.random.default_rng(1),np.random.default_rng(2),k,prepared,budget_ns=10**15,max_steps=cap,patience=p)
            assert str(result["reason"])==expected or (expected=="patience" and str(result["reason"])=="iteration_limit")
    cfg=read(CONFIG)
    assert recommended_rank(317080)==797 and recommended_rank(7733822)==3933
    assert recommended_rank(7)==4 and recommended_rank(8)==5
    assert not resource_plan(dict(n=8_000_000,m=10_000_000),cfg,53_000_000_000,10**12)["ram_ok"]
    assert all(recommended_rank(g["n"])==cfg["recommended_ranks"][g["name"]] for g in cfg["graphs"])
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as td:
        f=Path(td)/"test.npz"
        yy,st=eva_numba.solve_eva_numba(a,rank=recommended_rank(a.shape[0]),max_sweeps=2,checkpoint_path=f,checkpoint_every=1,time_target_seconds=1000)
        loaded,ls=load_eva_factor(f);np.testing.assert_allclose(yy,loaded)
        assert yy.shape==(9,5) and st["sweeps"]==ls["sweeps"] and np.isclose(chunked_objective(a,yy),st["objective"])
    print("PASS E043 OR stopping, resource guard, bounded EVA checkpoint and E038 tests",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("test","preflight","factor","search"));p.add_argument("--graph");p.add_argument("--archive",type=Path);p.add_argument("--output",type=Path);p.add_argument("--shard",type=int,choices=(0,1))
    args=p.parse_args()
    if args.stage=="test":test()
    elif args.stage=="preflight":preflight(args.archive)
    elif args.stage=="factor":factor(args.graph,args.archive)
    else:search(args.graph,args.archive,args.output,args.shard)
