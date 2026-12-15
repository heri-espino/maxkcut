"""E058 paired fixed-rank rounding; E052 exact arc kernels, extended batch width.
The run_path routine is adapted from archived E052; no edits to historical code.
"""
from __future__ import annotations
import argparse, json, os, platform, shutil, time, traceback
from pathlib import Path
import numpy as np
from scipy import sparse
from numba import set_num_threads, config
from threadpoolctl import threadpool_limits
from experiment052_rounding import (unit,tangent,score,guard,project,sweep_round,save,audit,proj,e36)
import experiment058_snap_rank100 as e58

GIB=2**30

METHODS=("gw","random-sweep","kmeansnm","centroid-sweep","parallel-sweep32","parallel-sweep96")
SETTINGS=dict(protocol="e058-rank100-six-method-pilot-v1",starts=1,threads=32,
    patience_directions=10,patience_parallel_batches=10,min_directions=1000,
    min_wall_seconds=100,max_wall_seconds=1200,max_rounds=10000,checkpoint_rounds=25,checkpoint_seconds=60)

def run_path(a,y,scales,normal,initial,initial_cut,method,seed,key,path,settings,test_rounds=None):
    """Checkpoint complete rounds; candidate scores and time are never flattened into fictitious sequential events."""
    r=normal.copy();x=initial.copy();prev=x.copy();best=float(initial_cut);failed=True
    rng=np.random.default_rng(seed);km_rng=np.random.default_rng([*seed,2])
    cut=[best];inc=[best];wall=[0];cpu=[0];eff=[0];intervals=[0]
    candidates=[];candidate_intervals=[];candidate_valid=[];subbatch_widths=[];subbatch_ns=[]
    records=[0];labels=[np.packbits(x)]
    last_record_eff=0;reason=None
    if path.exists():
        with np.load(path,allow_pickle=False) as z:
            state=json.loads(str(z["state"].item()))
            if state["key"]!=key:raise RuntimeError("Checkpoint identity mismatch")
            r=z["r"].copy();x=z["x"].copy();prev=z["prev"].copy()
            cut=z["cut"].tolist();inc=z["best"].tolist();wall=z["wall_ns"].tolist();cpu=z["cpu_ns"].tolist()
            eff=z["directions"].tolist();intervals=z["intervals"].tolist()
            candidates=z["candidate_cuts"].tolist();candidate_intervals=z["candidate_intervals"].tolist()
            candidate_valid=z["candidate_valid"].tolist();subbatch_widths=z["subbatch_widths"].tolist();subbatch_ns=z["subbatch_ns"].tolist()
            records=z["record_idx"].tolist();labels=list(z["record_labels"])
            rng.bit_generator.state=state["rng"];km_rng.bit_generator.state=state["km_rng"]
            best=inc[-1];failed=state["failed"];last_record_eff=state["last_record_eff"];reason=state["reason"]
    def arrays():
        return dict(cut=np.asarray(cut),best=np.asarray(inc),wall_ns=np.asarray(wall,np.int64),cpu_ns=np.asarray(cpu,np.int64),
                    directions=np.asarray(eff,np.int64),intervals=np.asarray(intervals,np.int64),
                    candidate_cuts=np.asarray(candidates,np.float64).reshape(-1,96),
                    candidate_intervals=np.asarray(candidate_intervals,np.int64).reshape(-1,96),
                    candidate_valid=np.asarray(candidate_valid,np.bool_).reshape(-1,96),
                    subbatch_widths=np.asarray(subbatch_widths,np.int64).reshape(-1,96),
                    subbatch_ns=np.asarray(subbatch_ns,np.int64).reshape(-1,96),
                    record_idx=np.asarray(records,np.int64),record_labels=np.asarray(labels,np.uint8),
                    r=r,x=x,prev=prev,state=np.asarray(json.dumps(dict(key=key,rng=rng.bit_generator.state,km_rng=km_rng.bit_generator.state,failed=bool(failed),last_record_eff=int(last_record_eff),reason=reason),sort_keys=True)),
                    reason=np.asarray(reason or "incomplete"))
    if reason is not None:return arrays()
    saved_wall=wall[-1];saved_round=len(cut)-1;prior_w=wall[-1];prior_c=cpu[-1]
    w0=time.perf_counter_ns();c0=time.process_time_ns()
    certified=a.nnz//2 if np.all(a.data==1) else None
    if certified is not None and best>=certified:reason="certified_optimum"
    # The parallel arm's patience is measured in whole unsuccessful batches.
    # Both arms still count individual proposals for effort and joint horizons.
    parallel=method in ("parallel-sweep32","parallel-sweep96")
    d={"parallel-sweep32":32,"parallel-sweep96":96}.get(method,1)
    patience=(d*settings["patience_parallel_batches"] if parallel
              else settings["patience_directions"])
    while reason is None:
        stable=False
        # Coupled Gaussian proposal stream across methods. PHS consumes 32 at once.
        z=rng.standard_normal((d,y.shape[1]))
        if method=="gw":
            rr=unit(z[0]);xx=(project(y,rr)>0).astype(np.uint8);value=score(a.indptr,a.indices,a.data,xx)
            cs=[value];ci=[1];cv=[True];sw=[1];sn=[0]
        elif method=="kmeansnm":
            centers=proj.centers_blocked(y,prev,km_rng,scales)
            xx=np.argmax(project(y,centers.T),axis=1).astype(np.uint8)
            value=score(a.indptr,a.indices,a.data,xx);stable=np.array_equal(xx,prev);prev=xx.copy()
            cs=[value];ci=[1];cv=[True];sw=[1];sn=[0];rr=r
        else:
            if method=="centroid-sweep":
                direction=None
                if not failed:
                    totals=proj.sums(y,x,scales)
                    direction=e36.direction(totals[1],totals[0],"centroid")
                v,_=e36.tangent(r,direction,z[0]);ts=np.asarray([v])
            else:ts=np.asarray([tangent(r,t) for t in z])
            rr,xx,value,cs,ci,cv,sw,sn=sweep_round(a,y,r,x,best,ts)
            if value>best+1e-8:r=rr.copy();x=xx.copy()
            failed=not value>best+1e-8
        eff.append(eff[-1]+d);intervals.append(intervals[-1]+int(sum(ci)))
        if value>best+1e-8:
            best=float(value);last_record_eff=eff[-1];records.append(len(cut));labels.append(np.packbits(xx))
        cut.append(float(value));inc.append(best)
        candidates.append(list(cs)+[float("nan")]*(96-len(cs)))
        candidate_intervals.append(list(ci)+[0]*(96-len(ci)))
        candidate_valid.append(list(cv)+[False]*(96-len(cv)))
        subbatch_widths.append(list(sw)+[0]*(96-len(sw)))
        subbatch_ns.append(list(sn)+[0]*(96-len(sn)))
        wall.append(prior_w+time.perf_counter_ns()-w0);cpu.append(prior_c+time.process_time_ns()-c0)
        rounds=len(cut)-1
        if certified is not None and best>=certified:reason="certified_optimum"
        elif stable:reason="stable"
        elif method!="kmeansnm" and eff[-1]-last_record_eff>=patience:reason="patience"
        elif eff[-1]>=settings["min_directions"] and wall[-1]>=settings["min_wall_seconds"]*1e9:reason="joint_horizon"
        elif wall[-1]>=settings["max_wall_seconds"]*1e9:reason="wall_limit"
        elif rounds>=settings["max_rounds"]:reason="round_limit"
        elif test_rounds is not None and rounds>=test_rounds:reason="test_rounds"
        if reason or rounds-saved_round>=settings["checkpoint_rounds"] or wall[-1]-saved_wall>=settings["checkpoint_seconds"]*1e9:
            guard()
            if shutil.disk_usage(path.parent if path.parent.exists() else path.parent.parent).free<5*GIB:raise OSError("Protected disk reserve exhausted")
            save(path,arrays())
            print(key["graph"],key["start"],method,"round",rounds,"effort",eff[-1],"best",best,"seconds",wall[-1]/1e9,"stop",reason,flush=True)
            prior_w=wall[-1];prior_c=cpu[-1];saved_wall=prior_w;saved_round=rounds;w0=time.perf_counter_ns();c0=time.process_time_ns()
    save(path,arrays());return arrays()


def warm():
    a=sparse.csr_matrix(np.ones((3,3))-np.eye(3))
    y=np.array([[1.,0.],[-1.,0.],[0.,1.]])
    r=unit(np.array([1.,1.])); x=(project(y,r)>0).astype(np.uint8)
    return a,y,r,x,score(a.indptr,a.indices,a.data,x)

def test():
    import tempfile
    set_num_threads(min(4,config.NUMBA_NUM_THREADS))
    a,y,r,x,b=warm()
    assert b==2
    with tempfile.TemporaryDirectory() as tmp, threadpool_limits(limits=1):
        for method in METHODS:
            key={"graph":"triangle","start":0,"method":method}
            p=Path(tmp)/(method+".npz")
            z=run_path(a,y,None,r,x,b,method,[58,1],key,p,SETTINGS)
            audit(z,a,b)
            d={"parallel-sweep32":32,"parallel-sweep96":96}.get(method,1)
            assert np.all(np.diff(z["directions"])==d)
            if method!="kmeansnm":
                assert str(z["reason"])=="patience" and int(z["directions"][-1])==10*d
            z2=run_path(a,y,None,r,x,b,method,[58,1],key,p,SETTINGS)
            np.testing.assert_array_equal(z["best"],z2["best"])
        ts=np.array([tangent(r,v) for v in np.random.default_rng(58).normal(size=(96,2))])
        one=sweep_round(a,y,r,x,b,ts,limit=1,guard_fn=lambda:None)
        chunk=sweep_round(a,y,r,x,b,ts,limit=4,guard_fn=lambda:None)
        np.testing.assert_array_equal(one[3],chunk[3])
        assert one[2]==chunk[2] and len(chunk[3])==96
    print("PASS six methods, 96 direction accounting, patience, subbatch equivalence and checkpoint replay",flush=True)

def run(archive,out):
    if platform.node().upper()!="PCAG103A-15" or os.getenv("RUNNER_NAME","").lower()!="action-runner-maxkut":
        raise RuntimeError("Wrong runner")
    cfg=e58.graphio.read(e58.CFG)
    specs={s["name"]:s for s in e58.graphio.read(Path("configs/experiment041-snap.json"))["graphs"]}
    out.mkdir(parents=True,exist_ok=True)
    root=archive/"six-method-pilot-v1";root.mkdir(parents=True,exist_ok=True)
    threads=min(SETTINGS["threads"],config.NUMBA_NUM_THREADS,os.cpu_count() or 1)
    set_num_threads(threads)
    a,y,r,x,b=warm()
    sweep_round(a,y,r,x,b,np.array([tangent(r,[1.,0.])]),guard_fn=lambda:None)
    del a,y,r,x
    rows=[];failures=[]
    for graph_id,(name,rank) in enumerate(cfg["jobs"]):
        if rank!=100:continue
        spec=specs[name]; folder=archive/name/"p100"; f=folder/"eva.npz"
        try:
            receipt=e58.graphio.read(folder/"result.json")
            if receipt["rank"]!=100 or receipt["factor_sha256"]!=e58.graphio.digest(f):
                raise ValueError("Frozen factor identity mismatch")
            a,meta=e58.load_graph(spec,archive)
            if receipt["graph_csr_file_sha256"]!=meta["csr_file_sha256"] or receipt["source_graph_sha256"]!=meta["source_sha256"]:
                raise ValueError("Graph hash mismatch")
            with np.load(f,allow_pickle=False) as z:
                y=z["vectors"]
            if y.shape!=(spec["n"],100) or y.dtype!=np.float64:raise ValueError("Factor shape or dtype")
            # Warm kernels outside search clock, share a single initial cut.
            with threadpool_limits(limits=threads):
                for start in range(SETTINGS["starts"]):
                    seed=[2026,58,graph_id,start]
                    normal=unit(np.random.default_rng([*seed,0]).standard_normal(100))
                    initial=(project(y,normal)>0).astype(np.uint8)
                    initial_cut=score(a.indptr,a.indices,a.data,initial)
                    for method in METHODS:
                        try:
                            key=dict(protocol=SETTINGS["protocol"],graph=name,start=start,method=method,
                                rank=100,factor_sha256=receipt["factor_sha256"],graph_sha256=meta["csr_file_sha256"],
                                threads=threads,machine=platform.node(),runner_name=os.getenv("RUNNER_NAME"),source_sha256=e58.graphio.digest(Path(__file__)),
                                kernel_sha256=e58.graphio.digest(Path("scripts/experiment052_rounding.py")))
                            path=root/name/f"{start:02d}"/(method+".npz");path.parent.mkdir(parents=True,exist_ok=True)
                            data=run_path(a,y,None,normal,initial,initial_cut,method,[*seed,1],key,path,SETTINGS)
                            audit(data,a,initial_cut)
                            compact=out/f"{name}-{start:02d}-{method}.npz"
                            save(compact,{k:data[k] for k in ("cut","best","wall_ns","cpu_ns","directions","intervals","candidate_cuts","candidate_intervals","candidate_valid","subbatch_widths","subbatch_ns","reason")})
                            rows.append(dict(**key,n=spec["n"],m=spec["m"],reference=spec["reference"],
                                initial_cut=float(initial_cut),best_cut=float(data["best"][-1]),rounds=len(data["cut"])-1,
                                directions=int(data["directions"][-1]),intervals=int(data["intervals"][-1]),
                                wall_seconds=float(data["wall_ns"][-1])/1e9,cpu_seconds=float(data["cpu_ns"][-1])/1e9,
                                reason=str(data["reason"]),path=compact.name,sha256=e58.graphio.digest(compact),
                                raw_sha256=e58.graphio.digest(path)))
                        except Exception as exc:
                            traceback.print_exc();failures.append(dict(graph=name,start=start,method=method,error=repr(exc)))
                        e58.write_json(out/"manifest.json",dict(settings=SETTINGS,records=rows,failures=failures,expected=15*SETTINGS["starts"]*len(METHODS)))
        except Exception as exc:
            traceback.print_exc();failures.append(dict(graph=name,error=repr(exc)))
        finally:
            e58.write_json(out/"manifest.json",dict(settings=SETTINGS,records=rows,failures=failures,expected=15*SETTINGS["starts"]*len(METHODS)))
            if "y" in locals():del y
            if "a" in locals():del a
    if failures or len(rows)!=15*SETTINGS["starts"]*len(METHODS):raise SystemExit(1)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("command",choices=["test","run"]);p.add_argument("--archive",type=Path);p.add_argument("--summary",type=Path);args=p.parse_args()
    if args.command=="test":test()
    else:run(args.archive,args.summary)
