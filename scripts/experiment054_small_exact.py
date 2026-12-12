"""E054: small graphs with integer exhaustive Max-Cut and fixed-factor rounding."""
from __future__ import annotations
import argparse, csv, json, math, os, time, platform, hashlib
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.optimize import linprog
import scipy, numba
from threadpoolctl import threadpool_limits
import experiment038_hs96 as h
from maxkcut.eva_numba import solve_eva_numba

PETERSEN = Path("papers/eva-rank-collapse/numerical_results.json")
TOL = 1e-10

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+"\n", encoding="utf-8")

def csvout(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

def instances():
    raw=np.asarray(json.loads(PETERSEN.read_text())["edge_list"], dtype=np.int64)
    yield "signed-petersen", 10, raw, None
    for n in (10,15,20):
        for density in (0.3,0.7):
            for rep in range(2):
                seed=540000+n*100+int(density*10)*10+rep
                rng=np.random.default_rng(seed)
                i,j=np.triu_indices(n,1)
                while True:
                    use=rng.random(len(i))<density
                    raw=np.column_stack((i[use]+1,j[use]+1,np.ones(use.sum(),dtype=np.int64)))
                    if connected_components(adjacency(n,raw),directed=False)[0]==1:break
                yield f"er-{n}-p{int(density*10)}-{rep}", n, raw, seed

def adjacency(n, raw):
    i,j=raw[:,:2].T-1; w=raw[:,2].astype(float)
    return sparse.csr_matrix((np.r_[w,w],(np.r_[i,j],np.r_[j,i])),shape=(n,n))

def labels(index,n):
    return ((np.uint64(index*2)>>np.arange(n,dtype=np.uint64))&1).astype(np.uint8)

def cut(raw,x):
    i,j=raw[:,:2].T-1
    return int(raw[x[i]!=x[j],2].sum())

def exhaustive(n,raw):
    """Fix vertex 1 to 0, score every complementary pair once, integer exact."""
    masks=2*np.arange(1<<(n-1),dtype=np.uint64)
    scores=np.zeros(len(masks),dtype=np.int64)
    for i,j,w in raw:
        scores += int(w)*(((masks>>np.uint64(i-1))^(masks>>np.uint64(j-1)))&1).astype(np.int64)
    return scores

def margin_lp(y,x):
    """Maximize t with signed projections >=t and |r_j|<=1."""
    n,p=y.shape
    signed=(2*x.astype(float)-1)[:,None]*y
    a=np.column_stack((-signed,np.ones(n)))
    result=linprog(np.r_[np.zeros(p),-1.],A_ub=a,b_ub=np.zeros(n),
                   bounds=[(-1.,1.)]*p+[(0.,None)],method="highs",
                   options={"primal_feasibility_tolerance":1e-9,"dual_feasibility_tolerance":1e-9})
    margin=None; normal=None
    if result.status==0 and result.x is not None:
        margin=float(result.x[-1]); r=result.x[:-1]; norm=np.linalg.norm(r)
        if norm>0 and np.isfinite(norm):
            r=r/norm; projection=y@r
            if np.min(np.abs(projection))>TOL and np.array_equal(projection>0,x):
                normal=r
    return int(result.status),margin,normal

def hyperplane(y,scores,raw,limit):
    """Search cut-descending patterns. All patterns for n<=10; cap otherwise."""
    n=len(y); cstar=int(scores.max()); start=time.perf_counter(); cpu=time.process_time()
    order=np.argsort(-scores,kind="stable")
    rows=[]; best=None; witness=None
    for idx in order[:len(order) if n<=10 else limit]:
        x=labels(int(idx),n); value=int(scores[idx]); status,margin,r=margin_lp(y,x)
        if r is not None:
            assert cut(raw,x)==value
            if best is None or value>best:best=value;witness=r.copy()
        rows.append(dict(index=int(idx),cut=value,lp_status=status,box_margin=margin,verified_strict=r is not None))
        if n>10 and r is not None:break
    # A verified normal attaining exact Max-Cut is an exact optimum of both problems.
    # Otherwise LP exclusions are floating-point diagnostics, not rigorous certificates.
    higher_unresolved=sum(r["lp_status"]!=0 or
                          (r["box_margin"] is not None and r["box_margin"]>TOL)
                          for r in rows if best is not None and r["cut"]>best)
    checked_through_best=best is not None and (len(rows)==len(order) or rows[-1]["cut"]<=best)
    status="unresolved"
    if best==cstar:status="certified_by_exact_combinatorial_upper"
    elif checked_through_best and not higher_unresolved:status="numerical_lp_optimum_not_certified"
    return rows,best,witness,dict(status=status,lp_calls=len(rows),
                all_patterns_tested=len(rows)==len(order),
                verified_patterns_in_tested=sum(r["verified_strict"] for r in rows),
                elapsed_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,
                exact_cut_upper=cstar,numerical_upper=best if status!="unresolved" else None)

def run(out,archive,starts,patience,cap,lp_limit,smoke=False):
    out=Path(out); archive=Path(archive); out.mkdir(parents=True,exist_ok=True);archive.mkdir(parents=True,exist_ok=True)
    all_rows=[]; graphs=[]; all_summary=[]
    with threadpool_limits(limits=1):
        for gid,(name,n,raw,seed) in enumerate(instances(),1001):
            if smoke and gid>1001:break
            p=math.ceil(math.sqrt(2*(n+1))); g=adjacency(n,raw)
            dest=out/name; dest.mkdir(exist_ok=True); full=archive/name;full.mkdir(exist_ok=True)
            np.savetxt(dest/"edges.txt",raw,fmt="%d",header=f"{n} {len(raw)}",comments="")
            t=time.perf_counter(); ct=time.process_time(); scores=exhaustive(n,raw)
            exact_s=time.perf_counter()-t; exact_cpu=time.process_time()-ct; cstar=int(scores.max())
            optimal=np.flatnonzero(scores==cstar)
            assert cut(raw,labels(int(optimal[0]),n))==cstar
            if name=="signed-petersen":assert cstar==36 and len(optimal)==2
            np.savez_compressed(dest/"exhaustive.npz",scores=scores,optimal_indices=optimal,
                                optimal_labels=labels(int(optimal[0]),n))
            y,eva=solve_eva_numba(g,rank=p,seed=2026,tolerance=1e-3,max_sweeps=10000)
            y=np.ascontiguousarray(y,dtype=np.float64)
            assert y.shape==(n,p) and np.allclose(np.linalg.norm(y,axis=1),1.)
            np.savez_compressed(dest/"eva.npz",Y=y)
            dump(dest/"eva.json",eva)
            lp_rows,hbest,normal,lp=hyperplane(y,scores,raw,lp_limit)
            csvout(dest/"hyperplane_lp.csv",lp_rows)
            if normal is not None:np.save(dest/"lp_best_normal.npy",normal)
            rows=[]; compact={}; strict_values=[]
            for s in range(starts):
                initial=None
                for method in h.METHODS:
                    d=h.trace(g,y,f"G{gid}",s,method,patience=patience,cap=cap)
                    h.audit(d,y,raw,method,patience=patience,cap=cap)
                    if initial is None:initial=float(d["cut"][0])
                    assert initial==d["cut"][0]
                    k=int(np.argmax(d["cut"])); val=int(d["cut"][k])
                    assert val<=cstar
                    strict=[]
                    for q,(packed,r) in enumerate(zip(d["labels"],d["normals"])):
                        x=np.unpackbits(packed)[:n]; proj=y@r
                        if np.min(np.abs(proj))>TOL and np.array_equal(proj>0,x):
                            strict.append(q)
                    kb=max(strict,key=lambda q:d["cut"][q]) if strict else None
                    strict_val=int(d["cut"][kb]) if kb is not None else None
                    if strict_val is not None:strict_values.append(strict_val)
                    direction_count=0 if method=="kmeansnm" else h.BATCH.get(method,1)*(len(d["cut"])-1)
                    row=dict(graph=name,n=n,rank=p,method=method,start=s+1,initial=int(initial),
                             cut=val,strict_cut=strict_val,exact_cut=cstar,exact_gap=cstar-val,
                             reached_exact=val==cstar,iterations=len(d["cut"])-1,directions=direction_count,
                             evaluated_intervals=int(d["intervals"].sum()),
                             time_to_best_s=float(d["wall_ns"][k]/1e9),wall_s=float(d["wall_ns"][-1]/1e9),
                             cpu_s=float(d["cpu_ns"][-1]/1e9),
                             stop=h.e38.policy(d["cut"],patience,bool(d["stable"]))[-1])
                    rows.append(row)
                    key=f"{s+1:02d}-{method}"
                    np.savez_compressed(full/(key+".npz"),**d)
                    for field in ("cut","best","wall_ns","cpu_ns","intervals","labels","normals"):
                        compact[key+"_"+field]=d[field]
                print(name,s+1,flush=True)
            if strict_values:
                heuristic_strict=max(strict_values)
                if hbest is None or heuristic_strict>hbest:
                    hbest=heuristic_strict
                    lp["status"]="unresolved"
                    lp["numerical_upper"]=None
                if hbest==cstar:
                    lp["status"]="certified_by_exact_combinatorial_upper"
                    lp["numerical_upper"]=cstar
            lp["best_observed_strict"]=hbest
            for row in rows:
                row["strict_hyperplane_lower"]=hbest
                row["strict_search_gap_to_observed"]=None if row["strict_cut"] is None or hbest is None else hbest-row["strict_cut"]
                row["hyperplane_status"]=lp["status"]
            csvout(dest/"per_start.csv",rows)
            np.savez_compressed(dest/"trajectories.npz",**compact)
            meta=dict(graph=name,n=n,edges=len(raw),rank=p,graph_seed=seed,
                      numerical_rank=int(np.linalg.matrix_rank(y)),singular_values=np.linalg.svd(y,compute_uv=False).tolist(),
                      exact_cut=cstar,exact_optima_mod_complement=len(optimal),all_partitions=len(scores),
                      central_general_position_upper=sum(math.comb(n-1,j) for j in range(p)),
                      exhaustive_wall_s=exact_s,exhaustive_cpu_s=exact_cpu,
                      eva_objective=eva["objective"],eva_sweeps=eva["sweeps"],eva_converged=eva["converged"],
                      hyperplane=lp)
            dump(dest/"manifest.json",meta);graphs.append(meta);all_rows.extend(rows)
            for method in h.METHODS:
                a=[r for r in rows if r["method"]==method]; v=np.array([r["cut"] for r in a])
                all_summary.append(dict(graph=name,n=n,rank=p,method=method,starts=len(a),
                    exact_cut=cstar,strict_hyperplane_lower=hbest,hyperplane_status=lp["status"],
                    best=int(v.max()),mean=float(v.mean()),median=float(np.median(v)),
                    q25=float(np.quantile(v,.25)),q75=float(np.quantile(v,.75)),
                    success_rate=float(np.mean(v==cstar)),mean_gap=float(np.mean(cstar-v)),
                    median_wall_s=float(np.median([r["wall_s"] for r in a])),
                    median_cpu_s=float(np.median([r["cpu_s"] for r in a])),
                    median_time_to_best_s=float(np.median([r["time_to_best_s"] for r in a]))))
            csvout(out/"per_start.csv",all_rows);csvout(out/"summary.csv",all_summary)
            dump(out/"manifest.json",dict(graphs=graphs,complete=False,starts=starts,patience=patience,cap=cap,
                    lp_limit=lp_limit,threads=numba.get_num_threads()))
    dump(out/"manifest.json",dict(graphs=graphs,complete=True,starts=starts,patience=patience,cap=cap,
        lp_limit=lp_limit,threads=numba.get_num_threads(),machine=platform.node(),platform=platform.platform(),python=platform.python_version(),
        numpy=np.__version__,scipy=scipy.__version__,numba=numba.__version__,
        sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in
                 [Path(__file__),Path(h.__file__),Path("scripts/experiment038_hs96_kernel.py")]}))

def test():
    raw=np.array([[1,2,1],[2,3,1],[1,3,1]],dtype=np.int64)
    s=exhaustive(3,raw);assert s.tolist()==[0,2,2,2]
    for i,v in enumerate(s):assert cut(raw,labels(i,3))==v
    a,b,r=margin_lp(np.eye(3),np.array([0,1,0],dtype=np.uint8))
    assert a==0 and b>0 and r is not None
    a,b,r=margin_lp(np.array([[1.,0.],[1.,0.]]),np.array([0,1],dtype=np.uint8))
    assert a==0 and abs(b)<1e-9 and r is None
    name,n,raw,_=next(instances())
    s=exhaustive(n,raw);assert s.max()==36 and np.count_nonzero(s==36)==2
    h.test()
    print("PASS E054 integer enumeration, LP witnesses and six-method kernel tests",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--smoke",action="store_true")
    p.add_argument("--out");p.add_argument("--archive");p.add_argument("--starts",type=int,default=30)
    p.add_argument("--patience",type=int,default=300);p.add_argument("--cap",type=int,default=5000)
    p.add_argument("--lp-limit",type=int,default=2000);a=p.parse_args()
    if a.test:test()
    else:run(a.out,a.archive,a.starts,a.patience,a.cap,a.lp_limit,a.smoke)
