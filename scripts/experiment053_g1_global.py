"""E053: fixed original G1 factor, six paired rounding arms and global margin MILP.
No G1 EVA solves. An unclosed floating-point MILP is never called exact.
"""
from __future__ import annotations
import argparse, csv, json, hashlib, os, platform, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.optimize import milp, Bounds, LinearConstraint
import numba
from threadpoolctl import threadpool_limits
import experiment033_raw_hyperplane_sweep as e33
import experiment037_best_known as e37
import experiment038_hs96 as h
import experiment038_patience300 as e38

def write_json(path, obj):
    e38.write_json(path, obj)

def save(path, d):
    e38.write_npz(path, d)

def cut(raw, x):
    i,j=raw[:,:2].astype(int).T-1
    return float(raw[:,2][x[i]!=x[j]].sum())

def margin_model(y, raw, target, seconds):
    """Maximize common strict margin over box-normalized directions at cut >= target.
    Positive integer G1 weights only. Continuous z is sufficient for threshold feasibility.
    """
    n,p=y.shape; m=len(raw)
    i,j=raw[:,:2].astype(int).T-1; w=raw[:,2]
    if np.any(w<=0) or np.any(w!=np.round(w)): raise ValueError("positive integral edges required")
    L=np.abs(y).sum(axis=1); T=float(L.min()); M=L+T
    I=sparse.diags(M); Y=sparse.csr_matrix(y); one=sparse.csr_matrix(np.ones((n,1)))
    Z=sparse.csr_matrix((n,m))
    E=sparse.coo_matrix((np.ones(2*m),(np.repeat(np.arange(m),2),np.column_stack((i,j)).ravel())),shape=(m,n)).tocsr()
    J=sparse.eye(m,format="csr"); Q=sparse.csr_matrix((m,p)); q=sparse.csr_matrix((m,1))
    A=sparse.bmat([[I,-Y,one,Z],[-I,Y,one,Z],[-E,Q,q,J],[E,Q,q,J],
                   [sparse.csr_matrix((1,n)),sparse.csr_matrix((1,p)),sparse.csr_matrix((1,1)),sparse.csr_matrix(w[None,:])]],format="csc")
    lo=np.r_[np.full(2*n+2*m,-np.inf),target]
    hi=np.r_[M,np.zeros(n+m),np.full(m,2.),np.inf]
    lower=np.r_[np.zeros(n),-np.ones(p),0.,np.zeros(m)]
    upper=np.r_[np.ones(n),np.ones(p),T,np.ones(m)]
    lower[0]=1. # strict signs can be globally complemented
    obj=np.zeros(n+p+1+m);obj[n+p]=-1.
    integrality=np.r_[np.ones(n,dtype=int),np.zeros(p+1+m,dtype=int)]
    return milp(obj,integrality=integrality,bounds=Bounds(lower,upper),
                constraints=LinearConstraint(A,lo,hi),
                options=dict(time_limit=max(.01,seconds),mip_rel_gap=0.,disp=True))

def check_candidate(res,y,raw,target):
    if res.x is None: return None
    n,p=y.shape; r=res.x[n:n+p]
    if not np.isfinite(r).all() or np.linalg.norm(r)==0:return None
    r=r/np.linalg.norm(r); proj=y@r; x=(proj>0).astype(np.uint8)
    value=cut(raw,x)
    if not np.array_equal(x,np.rint(res.x[:n]).astype(np.uint8)):return None
    if np.min(np.abs(proj))<=1e-10 or value<target:return None
    return r,x,value,float(np.min(np.abs(proj)))

def finite(v):
    return float(v) if v is not None and np.isfinite(v) else None

def test():
    from scipy import sparse
    h.old_kernel_test()
    y=np.eye(3);raw=np.array([[1,2,1],[2,3,1],[1,3,1]],float)
    a=margin_model(y,raw,2,10); assert check_candidate(a,y,raw,2)[2]==2
    b=margin_model(y,raw,3,10); assert b.status==2
    rng=np.random.default_rng(53); y=rng.normal(size=(23,5));y/=np.linalg.norm(y,axis=1)[:,None]
    a=np.triu(rng.integers(0,6,(23,23)),1);g=sparse.csr_matrix(a+a.T,dtype=float)
    i,j=np.triu_indices(len(y),1);raw=np.column_stack((i+1,j+1,a[i,j]))
    initial=[]
    for method in h.METHODS:
        d=h.trace(g,y,"G1",0,method,patience=3,cap=20);h.audit(d,y,raw,method,3,20)
        initial.append(d["cut"][0])
    assert len(set(initial))==1
    print("PASS margin model and six paired methods",flush=True)

def run(out, archive, starts, global_seconds):
    out=Path(out);archive=Path(archive);out.mkdir(parents=True,exist_ok=True);archive.mkdir(parents=True,exist_ok=True)
    graph,y,rec=e33.inputs("G1")
    raw=np.loadtxt(Path(rec["graph_path"].replace(chr(92),"/")),skiprows=1,ndmin=2)
    assert y.shape==(800,41) and len(raw)==19176 and np.all(raw[:,2]==1)
    ref=e37.references()["G1"]["reference"]
    identity=dict(factor_sha256=rec["factor_sha256"],graph_sha256=rec["graph_sha256"],
                  starts=starts,patience=h.P,cap=h.CAP,global_seconds=global_seconds,
                  threads=numba.get_num_threads(),machine=platform.node(),
                  sources={str(p):e33.source_sha(p) for p in [Path(__file__),Path(h.__file__),Path("scripts/experiment038_hs96_kernel.py")]})
    meta=archive/"identity.json"
    if meta.exists():assert json.loads(meta.read_text())==identity
    else:write_json(meta,identity)
    svals=np.linalg.svd(y,compute_uv=False)
    write_json(out/"manifest.json",dict(identity=identity,shape=list(y.shape),singular_values=svals.tolist(),
              numerical_rank=int(np.linalg.matrix_rank(y)),reference=ref,complete=False))
    rows=[];best=-1.;best_r=None;best_x=None;best_source=None
    strict_best=-1.
    with threadpool_limits(limits=1):
        for s in range(starts):
            initial=None
            for method in h.METHODS:
                p=archive/f"{s+1:02d}-{method}.npz"; j=p.with_suffix(".json")
                if j.exists():
                    assert json.loads(j.read_text())["sha256"]==e33.sha(p)
                    with np.load(p,allow_pickle=False) as z:d={k:z[k] for k in z.files}
                else:
                    d=h.trace(graph,y,"G1",s,method);h.audit(d,y,raw,method)
                    save(p,d);write_json(j,dict(sha256=e33.sha(p)))
                if initial is None:initial=d["cut"][0]
                assert initial==d["cut"][0]
                k=int(np.argmax(d["cut"]));value=float(d["cut"][k]);r=d["normals"][k];x=np.unpackbits(d["labels"][k])[:len(y)]
                assert cut(raw,x)==value
                if value>best:best=value;best_r=r.copy();best_x=x.copy();best_source=f"{method}:{s+1}"
                for q in np.argsort(-d["cut"],kind="stable"):
                    if d["cut"][q]<=strict_best:break
                    rr=d["normals"][q];xx=np.unpackbits(d["labels"][q])[:len(y)];pr=y@rr
                    if np.min(np.abs(pr))>1e-10 and np.array_equal(pr>0,xx):
                        strict_best=float(d["cut"][q]);break
                rows.append(dict(method=method,start=s+1,initial=float(initial),cut=value,reference=ref,
                                 time_to_best_s=float(d["wall_ns"][k]/1e9),total_wall_s=float(d["wall_ns"][-1]/1e9),
                                 cpu_to_best_s=float(d["cpu_ns"][k]/1e9),total_cpu_s=float(d["cpu_ns"][-1]/1e9),
                                 iterations=len(d["cut"])-1,intervals=int(d["intervals"].sum()),
                                 stop=e38.policy(d["cut"],h.P,bool(d["stable"]))[-1]))
                h.csvout(out/"per_start.csv",rows)
                save(out/"best_heuristic.npz",dict(normal=best_r,labels=best_x,cut=np.array(best)))
                print(s+1,method,value,flush=True)
        summary=[]
        for method in h.METHODS:
            a=[v for v in rows if v["method"]==method];c=np.array([v["cut"] for v in a])
            summary.append(dict(method=method,best=float(c.max()),mean=float(c.mean()),median=float(np.median(c)),
                                q25=float(np.quantile(c,.25)),q75=float(np.quantile(c,.75)),
                                first_best_run_s=min(v["time_to_best_s"] for v in a if v["cut"]==c.max()),
                                median_wall_s=float(np.median([v["total_wall_s"] for v in a])),
                                total_wall_s=sum(v["total_wall_s"] for v in a),total_cpu_s=sum(v["total_cpu_s"] for v in a)))
        h.csvout(out/"summary.csv",summary)
        # Global decision search is seeded with the best strict feasible target.
        # It uses no heuristic solution as a claimed upper bound.
        clock=time.perf_counter();cpu=time.process_time(); history=[]
        lower=best; status="budget_exhausted"; upper=None
        while time.perf_counter()-clock<global_seconds:
            target=int(lower)+1
            remaining=global_seconds-(time.perf_counter()-clock)
            res=margin_model(y,raw,target,remaining)
            candidate=check_candidate(res,y,raw,target)
            record=dict(target=target,status=int(res.status),message=str(res.message),
                        max_margin_incumbent=finite(-res.fun if res.fun is not None else None),
                        max_margin_solver_upper=finite(-res.mip_dual_bound if getattr(res,"mip_dual_bound",None) is not None else None),
                        elapsed_s=time.perf_counter()-clock,cpu_s=time.process_time()-cpu,
                        verified_cut=candidate[2] if candidate else None)
            history.append(record)
            if candidate:
                r,x,lower,margin=candidate
                record["verified_unit_margin"]=margin
                save(out/"best_global.npz",dict(normal=r,labels=x,cut=np.array(lower)))
                print("Global improved:",lower,flush=True)
            elif res.status==2:
                status="solver_reports_target_infeasible";upper=target-1
            elif res.status==0:
                status="solver_stopped_without_verified_positive_margin"
            else:status="global_search_unresolved"
            write_json(out/"global_progress.json",dict(best_observed=lower,history=history,status=status,
                solver_reported_cut_upper=upper,rigorous_certificate=False))
            if not candidate:break
        write_json(out/"manifest.json",dict(identity=identity,shape=list(y.shape),singular_values=svals.tolist(),
            numerical_rank=int(np.linalg.matrix_rank(y)),reference=ref,complete=True,heuristic_best=best,
            heuristic_best_source=best_source,best_verified_strict_heuristic=strict_best,global_best_observed=lower,
            global_status=status,global_wall_s=time.perf_counter()-clock,global_cpu_s=time.process_time()-cpu,
            solver_reported_cut_upper=upper,rigorous_certificate=False,
            archive_files=[dict(path=p.name,sha256=e33.sha(p)) for p in sorted(archive.glob("*.npz"))]))
        print("DONE",best,lower,status,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--out");p.add_argument("--archive")
    p.add_argument("--starts",type=int,default=30);p.add_argument("--global-seconds",type=float,default=7200)
    a=p.parse_args()
    if a.test:test()
    else:run(a.out,a.archive,a.starts,a.global_seconds)
