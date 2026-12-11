"""Experiment038 fresh-EVA six-arm matched G1-G10 patience extension."""
from __future__ import annotations
import argparse,csv,hashlib,json,os,platform,shutil,time
from pathlib import Path
import numpy as np
import scipy,numba
from threadpoolctl import threadpool_limits
import experiment033_raw_hyperplane_sweep as e33
import experiment036_inertia_guided as e36
import experiment037_best_known as e37
import experiment038_patience300 as e38
from experiment038_prepared_sweep import prepare,optimize_prepared
from experiment038_hs96_kernel import batch,tangent,test as old_kernel_test
from maxkcut.eva_numba import solve_eva_numba
from maxkcut.eva import load_eva_factor,vector_objective
from maxkcut.io import load_graph

METHODS=("gw","random-sweep","centroid-sweep","kmeansnm","parallel-sweep32","parallel-sweep96")
GRAPHS=tuple(f"G{i}" for i in range(1,11))
BATCH={"parallel-sweep32":32,"parallel-sweep96":96}
P=300
CAP=5000
STARTS=30
def sha(p):return e38.digest(p)
def dump(p,d):e38.write_json(p,d)
def proposal_rng(g,s):return np.random.default_rng(np.random.SeedSequence([e37.SEED,37,int(g[1:]),s,1]))

def trace(graph,y,g,s,method,patience=P,cap=CAP):
    prep=prepare(graph);edges=prep[1]
    init=e37.rng_for(g,s)
    centers=init.standard_normal((2,y.shape[1]));centers[1]=-centers[0]
    centers/=np.linalg.norm(centers,axis=1)[:,None]
    r=centers[1].copy();x=(y@r>0).astype(np.uint8)
    c=e33.score(edges,x);best=c;last=0;failed=True;stable=False
    rng=proposal_rng(g,s)
    # Compile/warm all relevant kernels outside timed search on the real graph.
    if method in BATCH:batch(prep,y,r,x,c,np.random.default_rng(0),BATCH[method])
    elif method in ("random-sweep","centroid-sweep"):
        optimize_prepared(prep,y,r,tangent(r,np.random.default_rng(0).normal(size=y.shape[1])))
    cuts=[c];labels=[np.packbits(x)];normals=[r.copy()];intervals=[1]
    wall=[0];cpu=[0];candidate_cuts=[];candidate_valid=[];candidate_intervals=[]
    w0=time.perf_counter_ns();p0=time.process_time_ns()
    for t in range(1,cap+1):
        if method=="gw":
            rr=e33.unit(rng.standard_normal(y.shape[1]));xx=(y@rr>0).astype(np.uint8)
            c=e33.score(edges,xx);iv=1
        elif method=="kmeansnm":
            centers=e38.update_centers(y,x,init)
            xx=np.argmax(y@centers.T,axis=1).astype(np.uint8)
            c=e33.score(edges,xx);iv=1
            v=centers[1]-centers[0];norm=np.linalg.norm(v)
            rr=v/norm if norm>1e-13 else np.zeros_like(v)
            stable=np.array_equal(x,xx);x=xx.copy()
        elif method in BATCH:
            rr,xx,c,values,ivs,valid=batch(prep,y,r,x,best,rng,BATCH[method])
            iv=int(ivs.sum());candidate_cuts.append(values);candidate_valid.append(valid);candidate_intervals.append(ivs)
        else:
            z=rng.standard_normal(y.shape[1])
            if method=="centroid-sweep":
                q=None
                if not failed:
                    _,a,b=e36.geometry(y,x);q=e36.direction(a,b,"centroid")
                v,_=e36.tangent(r,q,z)
            else:v=tangent(r,z)
            rr,xx,info=optimize_prepared(prep,y,r,v)
            c=e33.score(edges,xx);iv=info["distinct_events"]+1
            assert abs(c-info["realized_arc_cut"])<=1e-7 and c>=best-1e-7
        hit=c>best+e38.EPS
        if hit:
            best=c;last=t
            if method in BATCH or method in ("random-sweep","centroid-sweep"):
                r=rr.copy();x=xx.copy()
        failed=not hit
        cuts.append(c);labels.append(np.packbits(xx));normals.append(rr.copy());intervals.append(iv)
        wall.append(time.perf_counter_ns()-w0);cpu.append(time.process_time_ns()-p0)
        if stable or t-last>=patience:break
    d=dict(cut=np.asarray(cuts),best=np.maximum.accumulate(cuts),labels=np.asarray(labels),normals=np.asarray(normals),
           intervals=np.asarray(intervals),wall_ns=np.asarray(wall),cpu_ns=np.asarray(cpu),stable=np.asarray(stable))
    if method in BATCH:d.update(candidate_cuts=np.asarray(candidate_cuts),candidate_valid=np.asarray(candidate_valid),candidate_intervals=np.asarray(candidate_intervals))
    return d

def audit(d,y,raw,method,patience=P,cap=CAP):
    i,j=raw[:,:2].astype(int).T-1;w=raw[:,2];c=d["cut"]
    assert np.isfinite(c).all() and np.all(np.diff(d["best"])>=-1e-7)
    assert len(c)==len(d["labels"])==len(d["normals"])==len(d["intervals"])
    for key in ("wall_ns","cpu_ns"):assert d[key][0]==0 and np.all(np.diff(d[key])>=0)
    stop,_,_,why=e38.policy(c,patience,bool(d["stable"]))
    assert stop==len(c)-1 and (why!="cap" or stop==cap)
    for packed,r,v in zip(d["labels"],d["normals"],c):
        x=np.unpackbits(packed)[:len(y)];projection=y@r
        assert not np.any(np.abs(projection[(projection>0)!=x])>1e-10)
        assert abs(float(w[x[i]!=x[j]].sum())-v)<=1e-7
    if method in BATCH:
        assert d["candidate_cuts"].shape==(len(c)-1,BATCH[method])
        assert d["candidate_valid"].shape==d["candidate_cuts"].shape
        np.testing.assert_allclose(c[1:],np.maximum(c[:-1],d["candidate_cuts"].max(axis=1)),rtol=0,atol=1e-7)
        np.testing.assert_array_equal(d["intervals"][1:],d["candidate_intervals"].sum(axis=1))

def inputs(g):
    rec=next(r for r in json.loads(e33.INVENTORY.read_text(encoding="utf8"))["records"] if r["graph"]==g)
    path=Path(rec["graph_path"].replace("\\","/"));raw=path.read_bytes();lf=raw.replace(b"\r\n",b"\n")
    assert rec["graph_sha256"] in {hashlib.sha256(v).hexdigest() for v in (raw,lf,lf.replace(b"\n",b"\r\n"))}
    case_path=Path(rec["factor_source"].replace("\\","/"))/"cases"/(g+".json")
    case=json.loads(case_path.read_text(encoding="utf8"))
    assert case["graph_sha256"]==rec["graph_sha256"] and case["factor_rank"]==rec["rank"]
    return load_graph(path),np.loadtxt(path,skiprows=1,ndmin=2),rec,case

def csvout(path,rows):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)

def run(g,archive,out):
    assert g in GRAPHS
    archive=Path(archive)/g;out=Path(out);archive.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    assert shutil.disk_usage(archive).free>=10*2**30,"Minimum archive free space is 10 GiB"
    graph,raw,rec,case=inputs(g);provenance=case["provenance"];ref=e37.references()[g]["reference"]
    factor=archive/"eva.npz"
    with threadpool_limits(limits=1):
        y,state=solve_eva_numba(graph,rank=rec["rank"],seed=provenance["seed"],tolerance=provenance["tolerance"],max_sweeps=provenance["max_sweeps"],checkpoint_path=factor,checkpoint_every=25)
        y=np.ascontiguousarray(y,dtype=np.float64)
        assert state["converged"] or state["sweeps"]==provenance["max_sweeps"]
        np.testing.assert_allclose(vector_objective(graph,y),state["objective"],atol=1e-5,rtol=1e-8)
        ident=dict(graph=g,graph_sha256=rec["graph_sha256"],factor_sha256=sha(factor),historical_factor_sha256=rec["factor_sha256"],
                   rank=rec["rank"],patience=P,cap=CAP,starts=STARTS,threads=numba.get_num_threads(),machine=platform.node(),
                   numpy=np.__version__,scipy=scipy.__version__,numba=numba.__version__,
                   source={p:e33.source_sha(p) for p in ("scripts/experiment038_hs96.py","scripts/experiment038_hs96_kernel.py","scripts/experiment038_prepared_sweep.py","scripts/experiment036_inertia_guided.py","scripts/experiment037_best_known.py","scripts/experiment038_patience300.py","src/maxkcut/eva_numba.py","src/maxkcut/eva.py")})
        print(g,"EVA",state["sweeps"],"converged",state["converged"],"objective",state["objective"],flush=True)
        rows=[];compact={};files=[]
        for s in range(STARTS):
            initial=None
            for method in METHODS:
                p=archive/f"{s+1:02d}-{method}.npz";m=p.with_suffix(".json")
                if m.exists():
                    saved=json.loads(m.read_text());assert saved["identity"]==ident and saved["sha256"]==sha(p)
                    with np.load(p,allow_pickle=False) as z:d={k:z[k] for k in z.files}
                else:
                    assert shutil.disk_usage(archive).free>=10*2**30
                    d=trace(graph,y,g,s,method);audit(d,y,raw,method)
                    e38.write_npz(p,d);dump(m,dict(identity=ident,sha256=sha(p)))
                if initial is None:initial=float(d["cut"][0])
                assert initial==d["cut"][0]
                files.append(dict(path=p.name,sha256=sha(p),manifest_sha256=sha(m),bytes=p.stat().st_size))
                key=f"{s+1:02d}_{method}"
                for field in ("cut","best","wall_ns","cpu_ns","intervals"):compact[key+"_"+field]=d[field]
                iv=np.cumsum(d["intervals"])
                for patience in e38.PATIENCES:
                    t,v,last,why=e38.policy(d["cut"],patience,bool(d["stable"]))
                    rows.append(dict(graph=g,start=s+1,method=method,patience=patience,stop=t,last_record=last,reason=why,cut=v,quality=100*v/ref,initial=initial,reference=ref,seconds=d["wall_ns"][t]/1e9,cpu_seconds=d["cpu_ns"][t]/1e9,intervals=int(iv[t]),directions=(0 if method=="kmeansnm" else BATCH.get(method,1)*t)))
                print(g,s+1,method,"best",d["best"][-1],"attempts",len(d["cut"])-1,flush=True)
            # Publish a compact partial checkpoint after each matched seed.
            csvout(out/"per_start_policy.csv",rows);e38.write_npz(out/"trajectories.npz",compact)
            dump(out/"manifest.json",dict(identity=ident,eva=state,complete=s+1==STARTS,completed_starts=s+1,archive_root=str(archive.resolve()),files=files,policy_sha256=sha(out/"per_start_policy.csv"),trajectory_sha256=sha(out/"trajectories.npz")))
        shutil.copy2(factor,out/"eva.npz")

def test():
    from scipy import sparse
    old_kernel_test()
    rng=np.random.default_rng(53);y=rng.normal(size=(23,5));y/=np.linalg.norm(y,axis=1)[:,None]
    a=np.triu(rng.integers(-3,6,(23,23)),1);g=sparse.csr_matrix(a+a.T,dtype=float)
    i,j=np.triu_indices(len(y),1);raw=np.column_stack((i+1,j+1,a[i,j]))
    r=e33.unit(rng.normal(size=5));x=(y@r>0).astype(np.uint8);prep=prepare(g);c=e33.score(prep[1],x)
    q=batch(prep,y,r,x,c,np.random.default_rng(1),32);z=batch(prep,y,r,x,c,np.random.default_rng(1),96)
    np.testing.assert_array_equal(q[3],z[3][:32]);assert z[2]>=q[2] and z[2]==max(c,z[3].max())
    n=numba.get_num_threads()
    try:
        numba.set_num_threads(1);k=batch(prep,y,r,x,c,np.random.default_rng(1),96)
        numba.set_num_threads(n)
        for l in range(6):np.testing.assert_array_equal(k[l],z[l])
    finally:numba.set_num_threads(n)
    for m in METHODS:
        d=trace(g,y,"G1",0,m,patience=3,cap=20);audit(d,y,raw,m,3,20)
    f,meta=solve_eva_numba(g,rank=5,max_sweeps=10,seed=2026)
    assert f.shape==(23,5) and np.isfinite(meta["objective"])
    print("PASS six methods, same-start audit, nested 32/96, thread invariance, EVA",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true")
    p.add_argument("--graph",choices=GRAPHS);p.add_argument("--archive");p.add_argument("--output");a=p.parse_args()
    if a.test:test()
    else:
        assert a.graph and a.archive and a.output
        run(a.graph,a.archive,a.output)
