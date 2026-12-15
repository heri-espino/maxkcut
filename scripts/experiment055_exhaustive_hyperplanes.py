"""E055: exhaustive sign-pattern LP scan on the frozen Windows E054 factors.
Exact max cut is already certified; classification counts are numerical.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, os, platform, time, warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import numpy as np
import scipy
from scipy.optimize import linprog, OptimizeWarning
from threadpoolctl import threadpool_limits

SOURCE=Path("results/small/experiment054-small-exact-rounding/windows-run-48932437161-1")
TOL=1e-10
Y=None
LIMITS=None

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p,x):
    p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def csvout(p,rows):
    with p.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

def init(y):
    global Y,LIMITS
    Y=np.asarray(y,dtype=float)
    LIMITS=threadpool_limits(limits=1)
    warnings.filterwarnings("ignore",category=OptimizeWarning,message="Unrecognized options.*")

def signs(idx,n):
    return ((np.uint64(2*idx)>>np.arange(n,dtype=np.uint64))&1).astype(np.uint8)

def exact_scores(n,raw):
    masks=2*np.arange(1<<(n-1),dtype=np.uint64)
    v=np.zeros(len(masks),dtype=np.int64)
    for i,j,w in raw:
        v+=int(w)*(((masks>>np.uint64(i-1))^(masks>>np.uint64(j-1)))&1).astype(np.int64)
    return v

def scan_chunk(lo,hi):
    n,p=Y.shape; t0=time.process_time()
    obj=np.r_[np.zeros(p),-1.]
    a=np.ones((n,p+1))
    zero=np.zeros(n)
    bounds=[(-1.,1.)]*p+[(0.,None)]
    margin=np.full(hi-lo,np.nan)
    state=np.zeros(hi-lo,np.uint8) # 0 numerical zero/small margin, 1 strict witness, 2 unresolved
    solver=np.empty(hi-lo,np.int8)
    idxs=[];normals=[];unit_margins=[]
    for idx in range(lo,hi):
        x=signs(idx,n);a[:,:p]=-(2*x.astype(float)-1)[:,None]*Y
        res=linprog(obj,A_ub=a,b_ub=zero,bounds=bounds,method="highs",
                    options={"primal_feasibility_tolerance":1e-9,"dual_feasibility_tolerance":1e-9,"threads":1})
        j=idx-lo;solver[j]=res.status
        if res.status!=0 or res.x is None:
            state[j]=2;continue
        margin[j]=res.x[-1]
        r=res.x[:-1];norm=np.linalg.norm(r)
        if norm>0 and np.isfinite(norm):
            r=r/norm;proj=Y@r;mm=float(np.min(np.abs(proj)))
            if mm>TOL and np.array_equal(proj>0,x):
                state[j]=1;idxs.append(idx);normals.append(r);unit_margins.append(mm);continue
        if not np.isfinite(margin[j]) or margin[j]>TOL:state[j]=2
    return (lo,hi,state,solver,margin,np.array(idxs,dtype=np.int64),
            np.asarray(normals,dtype=float).reshape(-1,p),np.asarray(unit_margins),time.process_time()-t0)

def audit_witnesses(y,raw,scores,ids,normals):
    i,j=raw[:,:2].T-1;w=raw[:,2]
    for k,r in zip(ids,normals):
        x=signs(int(k),len(y));z=y@r
        assert np.min(np.abs(z))>TOL and np.array_equal(z>0,x)
        assert np.isclose(np.linalg.norm(r),1.)
        assert int(w[x[i]!=x[j]].sum())==int(scores[k])

def run(source,out,archive,workers,chunk,smoke):
    source=Path(source);out=Path(out);archive=Path(archive)
    out.mkdir(parents=True,exist_ok=True);archive.mkdir(parents=True,exist_ok=True)
    old=json.loads((source/"manifest.json").read_text())
    assert old["complete"] and len(old["graphs"])==13 and old["machine"].upper()=="PCAG103A-13"
    previous=list(csv.DictReader((source/"summary.csv").open()))
    perstart=list(csv.DictReader((source/"per_start.csv").open()))
    assert len(previous)==78 and len(perstart)==2340
    summaries=[];comparison=[]
    for meta in old["graphs"]:
        name=meta["graph"];n=meta["n"];p=meta["rank"]
        src=source/name;dest=out/name;dest.mkdir(exist_ok=True)
        ck=archive/name;ck.mkdir(exist_ok=True)
        with np.load(src/"eva.npz",allow_pickle=False) as f:y=f["Y"]
        with np.load(src/"exhaustive.npz",allow_pickle=False) as f:scores=f["scores"]
        raw=np.loadtxt(src/"edges.txt",skiprows=1,dtype=np.int64,ndmin=2)
        assert y.shape==(n,p) and p==math.ceil(math.sqrt(2*(n+1)))
        assert len(scores)==2**(n-1) and np.array_equal(scores,exact_scores(n,raw))
        cstar=int(scores.max());assert cstar==meta["exact_cut"]
        total=len(scores); spans=[(i,min(i+chunk,total)) for i in range(0,total,chunk)]
        actual_workers=min(workers,len(spans))
        states=np.full(total,255,np.uint8);solver=np.full(total,-1,np.int8);margins=np.full(total,np.nan)
        ids=[];normals=[];unit_margins=[];cpu=0.;processed=0;best=None;first_optimum=None
        clock=time.perf_counter()
        with ProcessPoolExecutor(max_workers=actual_workers,initializer=init,initargs=(y,)) as pool:
            futures=[pool.submit(scan_chunk,a,b) for a,b in spans]
            for f in as_completed(futures):
                lo,hi,s,status,margin,ix,rs,ms,ct=f.result()
                arrived=time.perf_counter()-clock
                assert np.all(states[lo:hi]==255)
                states[lo:hi]=s;solver[lo:hi]=status;margins[lo:hi]=margin
                assert np.array_equal(ix,lo+np.flatnonzero(s==1))
                audit_witnesses(y,raw,scores,ix,rs)
                if len(ix):
                    candidate=int(scores[ix].max())
                    best=candidate if best is None else max(best,candidate)
                    if candidate==cstar and first_optimum is None:first_optimum=arrived
                    ids.append(ix);normals.append(rs);unit_margins.append(ms)
                cpu+=ct;processed+=hi-lo
                np.savez_compressed(ck/f"{lo:07d}.npz",lo=lo,hi=hi,state=s,solver=status,margin=margin,
                                    indices=ix,normals=rs,unit_margins=ms,cpu_s=ct,observed_s=arrived)
                if processed==total or processed//16384!=(processed-(hi-lo))//16384:
                    print(name,processed,"/",total,"best",best,"seconds",round(arrived,2),flush=True)
        wall=time.perf_counter()-clock
        assert processed==total and np.all(states!=255)
        ix=np.concatenate(ids) if ids else np.empty(0,np.int64)
        rs=np.concatenate(normals) if normals else np.empty((0,p))
        ms=np.concatenate(unit_margins) if unit_margins else np.empty(0)
        order=np.argsort(ix);ix,rs,ms=ix[order],rs[order],ms[order]
        assert np.array_equal(ix,np.flatnonzero(states==1))
        assert len(ix)<=sum(math.comb(n-1,j) for j in range(p))
        assert best==cstar, f"Full scan did not reproduce known strict witness on {name}"
        np.savez_compressed(dest/"all_patterns.npz",state=states,solver_status=solver,box_margin=margins,
                            verified_indices=ix,verified_normals=rs,verified_unit_margins=ms)
        summary=dict(graph=name,n=n,dimension=p,exact_cut=cstar,hyperplane_best=best,
                     patterns_checked=total,verified_strict=int(len(ix)),numerical_small_or_zero=int(np.sum(states==0)),
                     unresolved=int(np.sum(states==2)),general_position_upper=sum(math.comb(n-1,j) for j in range(p)),
                     exact_maximum_certified=best==cstar,classification_rigorous=False,
                     scan_wall_s=wall,scan_worker_cpu_s=cpu,first_optimum_observed_s=first_optimum,
                     workers=actual_workers,chunk_size=chunk,original_exhaustive_wall_s=meta["exhaustive_wall_s"],
                     factor_sha256=digest(src/"eva.npz"),scores_sha256=digest(src/"exhaustive.npz"))
        dump(dest/"manifest.json",summary);summaries.append(summary)
        def add(method,best,success,search_s,total_s,cpu_s,gap,starts):
            comparison.append(dict(graph=name,n=n,dimension=p,method=method,best_cut=best,exact_cut=cstar,
                                   best_gap=cstar-best,mean_gap=gap,success_rate=success,starts=starts,
                                   median_or_observed_time_to_best_s=search_s,total_search_wall_s=total_s,
                                   total_search_cpu_s=cpu_s))
        add("exhaustive-binary",cstar,1.,meta["exhaustive_wall_s"],meta["exhaustive_wall_s"],meta["exhaustive_cpu_s"],0.,1)
        add("exhaustive-hyperplane-lp",best,1.,first_optimum,wall,cpu,0.,1)
        for row in previous:
            if row["graph"]!=name:continue
            rr=[r for r in perstart if r["graph"]==name and r["method"]==row["method"]]
            assert len(rr)==30
            add(row["method"],int(row["best"]),float(row["success_rate"]),float(row["median_time_to_best_s"]),
                sum(float(r["wall_s"]) for r in rr),sum(float(r["cpu_s"]) for r in rr),float(row["mean_gap"]),30)
        csvout(out/"summary.csv",summaries);csvout(out/"comparison.csv",comparison)
        dump(out/"manifest.json",dict(complete=False,graphs=summaries,machine=platform.node(),source=str(source),
                                     workers=workers,chunk=chunk,tolerance=TOL))
        if smoke:break
    assert len(summaries)==(1 if smoke else 13)
    assert sum(r["patterns_checked"] for r in summaries)==(512 if smoke else 2165248)
    dump(out/"manifest.json",dict(complete=True,smoke=smoke,graphs=summaries,machine=platform.node(),
                                 source=str(source),source_manifest_sha256=digest(source/"manifest.json"),
                                 script_sha256=digest(__file__),workers=workers,chunk=chunk,tolerance=TOL,
                                 python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__))

def test():
    init(np.eye(3));a=scan_chunk(0,4);assert np.all(a[2]==1)
    init(np.array([[1.,0.],[1.,0.]]));a=scan_chunk(0,2);assert a[2].tolist()==[1,0]
    init(np.array([[1.,0.],[-1.,0.]]));a=scan_chunk(0,2);assert a[2].tolist()==[0,1]
    print("PASS E055 strict sign feasibility and complementary indexing",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--smoke",action="store_true")
    p.add_argument("--source",default=str(SOURCE));p.add_argument("--out");p.add_argument("--archive")
    p.add_argument("--workers",type=int,default=16);p.add_argument("--chunk",type=int,default=1024)
    a=p.parse_args()
    if a.test:test()
    else:run(a.source,a.out,a.archive,a.workers,a.chunk,a.smoke)
