"""Experiment044: matched rounding comparison across three frozen EVA rank arms."""
from __future__ import annotations
import argparse,json,os,platform,shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
import psutil
from scipy import sparse
from threadpoolctl import threadpool_limits
import experiment041_snap as e41
import experiment042_snap as e42
import experiment043_snap as e43
import experiment033_raw_hyperplane_sweep as e33
import experiment038_patience300 as e38
from experiment038_prepared_sweep import prepare
from experiment044_trace import trace
from experiment043_snap import read,digest,check_space,independent_score,rngs,recommended_rank
METHODS=e43.METHODS
CONFIG=Path("configs/experiment044-rank-comparison.json")
ARMS=("rank25","rank1000","recommended")
WORKERS=24

def identity():
    return dict(protocol="five-graphs-rank-comparison-v1",sources={str(p):e33.source_sha(p) for p in
        (CONFIG,Path("scripts/experiment044_rank_comparison.py"),Path("scripts/experiment044_trace.py"))},
        inherited=e43.identity(),fixed25=e41.identity(),fixed1000=e42.identity())

def expected_rank(name,arm):
    n=e43.graph_spec(name)["n"]
    return {"rank25":25,"rank1000":1000,"recommended":recommended_rank(n)}[arm]

def factor_folder(root,name,arm,create=False):
    archives=root.parent.parent
    if arm=="rank25":folder=archives/"experiment041"/"snap-rounding-v1"/name;module=e41
    elif arm=="recommended":folder=archives/"experiment043"/"snap-recommended-rank-v1"/name;module=e43
    else:
        module=e42
        old=archives/"experiment042"/"snap-rank1000-v1"/name
        folder=old if (old/"factor.json").is_file() else root.parent/"rank1000-factors"/name
        if create and not (folder/"factor.json").is_file():e42.factor(name,folder.parent)
    meta=read(folder/"factor.json");saved=meta["identity"];current=module.identity()
    assert (module.factor_identity_compatible(saved,current,name) if arm=="rank25" else saved==current)
    assert meta["rank"]==expected_rank(name,arm) and meta["graph"]["spec"]==e43.graph_spec(name)
    return folder,meta

def verify_factor(root,name,arm,create=False):
    folder,meta=factor_folder(root,name,arm,create)
    assert read(folder/"graph.json")==meta["graph"]
    assert digest(folder/"graph.npz")==meta["graph"]["csr_file_sha256"]
    assert digest(folder/"source.mat")==meta["graph"]["source_sha256"]
    assert digest(folder/"eva.npz")==meta["checkpoint_sha256"]
    assert digest(folder/"factor.npy")==meta["factor_sha256"]
    y=np.load(folder/"factor.npy",mmap_mode="r")
    assert y.shape==(e43.graph_spec(name)["n"],meta["rank"]) and y.dtype==np.float64
    del y
    return folder,meta

def prepare_factor(root,name,arm):
    folder,meta=verify_factor(root,name,arm,True)
    dest=root/arm/name;dest.mkdir(parents=True,exist_ok=True)
    e38.write_json(dest/"factor_verified.json",dict(folder=str(folder.resolve()),factor=meta))
    print("Verified factor",name,arm,meta["rank"],meta["factor_sha256"],flush=True)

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
    if reason=="stagnation":assert len(cuts)-1-rid[-1]>=100
    elif reason=="joint_horizon":assert len(cuts)-1>=1000 and w[-1]>=100_000_000_000
    elif reason=="certified_optimum":assert cuts.max()==a.nnz//2
    else:assert reason=="stable"
    assert int(d["actual_wall_ns"])>=w[-1] and int(d["actual_cpu_ns"])>=p[-1]


def start_job(args):
    name,arm,s,root,folder,out,ident,factor_meta=args
    dest=root/arm/name/"starts"/f"{s:02d}";dest.mkdir(parents=True,exist_ok=True)
    with threadpool_limits(limits=1):
        a=sparse.load_npz(folder/"graph.npz")
        y=np.load(folder/"factor.npy",mmap_mode="r")
        prepared=prepare(a); e33.warmup()
        rows=[]
        for k0 in np.roll(np.arange(4),-(s%4)):
            k=int(k0);method=METHODS[k]
            kr,rng=rngs(name,s);r=-e33.unit(kr.standard_normal((2,y.shape[1]))[0]);x=(y@r>0).astype(np.uint8);c=e33.score(prepared[1],x)
            f=dest/f"{method}.npz";m=f.with_suffix(".json")
            key=dict(identity=ident,graph=name,arm=arm,start=s,method=method,factor_sha256=factor_meta["factor_sha256"],graph_sha256=factor_meta["graph"]["csr_file_sha256"])
            if m.exists():
                saved=read(m);assert saved["key"]==key and saved["sha256"]==digest(f)
                with np.load(f,allow_pickle=False) as z:d={key:z[key] for key in z.files}
                audit(d,a,c)
            else:
                check_space(dest)
                # Same graph warmup outside both clocks; use separate RNGs.
                wk,wr=rngs(name,s);wk.standard_normal((2,y.shape[1]))
                trace(a,y,r,x,c,wk,wr,k,prepared,certified=a.nnz//2,test_steps=1)
                progress=f.with_suffix(".progress.npz")
                d=trace(a,y,r,x,c,kr,rng,k,prepared,certified=a.nnz//2,progress=progress,key=key)
                audit(d,a,c)
                assert str(d["reason"])!="stable" or k==2
                assert str(d["reason"])!="stagnation" or k!=2
                e38.write_npz(f,d);e38.write_json(m,dict(key=key,sha256=digest(f)))
                progress.unlink(missing_ok=True)
            cuts=d["cut"];w=d["wall_ns"];p=d["cpu_ns"];rid=d["record_idx"]
            # Publish exact incumbent step path plus the final attempt and first attempt.
            idx=np.unique(np.r_[0,min(1,len(cuts)-1),rid,len(cuts)-1])
            cp=out/f"{name}-{s:02d}-{method}.npz"
            e38.write_npz(cp,dict(cut=np.maximum.accumulate(cuts)[idx],attempt=idx,wall_ns=w[idx],cpu_ns=p[idx]))
            row=dict(graph=name,arm=arm,eva_rank=factor_meta["rank"],start=s,method=method,n=a.shape[0],m=a.nnz//2,reference=factor_meta["graph"]["spec"]["reference"],initial_cut=float(c),best_cut=float(cuts.max()),cut100s=float(np.maximum.accumulate(cuts)[np.searchsorted(w,100_000_000_000,side="right")-1]),cut1000=float(np.maximum.accumulate(cuts)[min(1000,len(cuts)-1)]),attempts=len(cuts)-1,intervals=int(d["intervals"][1:].sum()),last_improvement=int(rid[-1]),wall_seconds=float(d["actual_wall_ns"])/1e9,cpu_seconds=float(d["actual_cpu_ns"])/1e9,reason=str(d["reason"]),path=cp.name,sha256=digest(cp),raw_path=f.relative_to(root).as_posix(),raw_sha256=digest(f),raw_metadata_sha256=digest(m),factor_sha256=factor_meta["factor_sha256"])
            rows.append(row);del d
            print(name,s,method,row["attempts"],row["best_cut"],row["reason"],flush=True)
        return rows


def search(name,arm,root,out,lo,hi):
    assert dict(graph=name,arm=arm,start=lo,end=hi) in read(CONFIG)["shards"]
    folder,meta=factor_folder(root,name,arm);ident=identity()
    receipt=read(root/arm/name/"factor_verified.json")
    assert receipt==dict(folder=str(folder.resolve()),factor=meta)
    assert digest(folder/"factor.npy")==meta["factor_sha256"] and digest(folder/"graph.npz")==meta["graph"]["csr_file_sha256"]
    out.mkdir(parents=True,exist_ok=True);check_space(root)
    spec=e43.graph_spec(name);estimate=256*spec["n"]+160*spec["m"]+1024*2**20
    available=psutil.virtual_memory().available
    remaining=int(.80*available)-spec["n"]*meta["rank"]*8
    if remaining<estimate:raise MemoryError("Insufficient RAM for one worker")
    workers=min(WORKERS,hi-lo,os.cpu_count() or 1,remaining//estimate)
    print("RAM-aware workers",workers,"of",WORKERS,"available",available,flush=True)
    rows=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        tasks=[pool.submit(start_job,(name,arm,s,root,folder,out,ident,meta)) for s in range(lo,hi)]
        for task in as_completed(tasks):rows.extend(task.result())
    assert len(rows)==(hi-lo)*4
    e38.write_json(out/"manifest.json",dict(identity=ident,graph=name,arm=arm,start=lo,end=hi,
        workers=workers,archive_root=str(root.resolve()),factor_folder=str(folder.resolve()),factor=meta,records=rows))

def test():
    e43.test()
    from tempfile import TemporaryDirectory
    rng=np.random.default_rng(41);a=sparse.csr_matrix(np.ones((9,9))-np.eye(9))
    y=rng.normal(size=(9,4));y/=np.linalg.norm(y,axis=1)[:,None]
    r=e33.unit(rng.normal(size=4));x=(y@r>0).astype(np.uint8)
    prepared=prepare(a);c=e33.score(prepared[1],x)
    def run(k,**kw):
        return trace(a,y,r,x,c,np.random.default_rng(1),np.random.default_rng(2),k,prepared,**kw)
    for k in (0,1,3):
        d=run(k,budget_ns=1,min_steps=4,patience=100)
        assert str(d["reason"])=="joint_horizon" and len(d["cut"])==5
        d=run(k,budget_ns=10**15,min_steps=1000,patience=1)
        assert str(d["reason"])=="stagnation"
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"resume.npz";opts=dict(budget_ns=1,min_steps=8,patience=100)
            expected=run(k,**opts)
            first=run(k,**opts,test_steps=3,progress=f,key={"test":k})
            assert str(first["reason"])=="test_steps" and f.is_file()
            got=run(k,**opts,progress=f,key={"test":k})
            for name in ("cut","intervals","record_idx","record_labels"):
                np.testing.assert_array_equal(got[name],expected[name])
    cfg=read(CONFIG);assert len(cfg["graphs"])==5
    for g in cfg["graphs"]:
        for arm in ARMS:
            assert sorted(s for q in cfg["shards"] if q["graph"]==g["name"] and q["arm"]==arm for s in range(q["start"],q["end"]))==list(range(48))
    print("PASS E044 later-of horizons, stagnation, resume equivalence, shard coverage",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("test","factor","search"));p.add_argument("--graph");p.add_argument("--arm",choices=ARMS);p.add_argument("--archive",type=Path);p.add_argument("--output",type=Path);p.add_argument("--lo",type=int);p.add_argument("--hi",type=int)
    a=p.parse_args()
    if a.stage=="test":test()
    elif a.stage=="factor":prepare_factor(a.archive,a.graph,a.arm)
    else:search(a.graph,a.arm,a.archive,a.output,a.lo,a.hi)
