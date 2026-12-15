"""E060: bounded one-graph timing diagnostic; no EVA solves or historical writes."""
from __future__ import annotations
import argparse,csv,hashlib,json,os,platform,shutil,subprocess,sys,tempfile,time
from pathlib import Path
import numpy as np
import scipy,numba,psutil
from scipy import sparse
from threadpoolctl import threadpool_limits,threadpool_info
import experiment058_rounding as e58r
from experiment058_rounding import unit,tangent,score,guard,project,sweep_round,save,audit,proj,e36,GIB,SETTINGS
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"results/snap/experiment058-rank100/run-49432165957-1/e058-receipts-1"
MODES=("original","preflight_outside","real_graph_warm")
METHODS=("gw","random-sweep")
ROUNDS=10
REPEATS=2
GRAPH="amazon"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def write(p,x):p.write_text(json.dumps(x,indent=2)+"\n",encoding="utf8")

def timed_path(a,y,scales,normal,initial,initial_cut,method,seed,key,path,settings,test_rounds=None,mode='original',scan_stats=None):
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
    scan0=time.perf_counter_ns()
    certified=a.nnz//2 if np.all(a.data==1) else None
    scan_stats['certification_ns']=time.perf_counter_ns()-scan0
    if certified is not None and best>=certified:reason="certified_optimum"
    # The parallel arm's patience is measured in whole unsuccessful batches.
    # Both arms still count individual proposals for effort and joint horizons.
    parallel=method in ("parallel-sweep32","parallel-sweep96")
    d={"parallel-sweep32":32,"parallel-sweep96":96}.get(method,1)
    patience=(d*settings["patience_parallel_batches"] if parallel
              else settings["patience_directions"])
    if mode!='original':
        w0=time.perf_counter_ns();c0=time.process_time_ns()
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


def run_arm(archive,out,method,mode,repeat):
    if platform.node().upper()!="PCAG103A-15" or os.getenv("RUNNER_NAME","").lower()!="action-runner-maxkut":
        raise RuntimeError("Wrong runner")
    out.mkdir(parents=True,exist_ok=True)
    prefix=out/f"{method}-{mode}-{repeat}"
    old=next(x for x in read(SRC/"six-method-pilot/manifest.json")["records"] if x["graph"]==GRAPH and x["method"]==method)
    frozen=archive/GRAPH/"p100"/"eva.npz"
    receipt=read(SRC/GRAPH/"p100"/"result.json")
    assert sha(frozen)==old["factor_sha256"]==receipt["factor_sha256"]
    spec=next(x for x in read(ROOT/"configs/experiment041-snap.json")["graphs"] if x["name"]==GRAPH)
    candidates=[archive.parent.parent/"experiment057"/"great-britain-hybrid-v1"/GRAPH,
                archive.parent.parent/"experiment041"/"snap-rounding-v1"/GRAPH,archive/"graphs"/GRAPH]
    for folder in candidates:
        p=folder/"graph.npz"
        if p.is_file() and sha(p)==old["graph_sha256"]:break
    else:raise FileNotFoundError("Frozen graph not present; no download or writes to historical archive")
    a=sparse.load_npz(p)
    assert a.shape==(spec["n"],spec["n"]) and a.nnz==2*spec["m"] and np.all(a.data==1)
    with np.load(frozen,allow_pickle=False) as z:y=z["vectors"]
    assert y.shape==(spec["n"],100) and y.dtype==np.float64
    numba.set_num_threads(old["threads"])
    seed=[2026,58,4,0]  # amazon is index 4 in frozen E058 jobs
    assert read(ROOT/"configs/experiment058-snap-rank100.json")["jobs"][seed[2]]==[GRAPH,100]
    historical=SRC/"six-method-pilot"/old["path"]
    assert sha(historical)==old["sha256"]
    with np.load(historical,allow_pickle=False) as z:expected={k:z[k][:ROUNDS+1].copy() for k in ("cut","best","wall_ns","cpu_ns","directions")}
    assert len(expected["cut"])==ROUNDS+1
    # Original E058 small-graph warm-up. New process per arm; disk/JIT caches may persist.
    with threadpool_limits(limits=old["threads"]):
        t=time.perf_counter_ns()
        toy,ty,tr,tx,tb=e58r.warm()
        sweep_round(toy,ty,tr,tx,tb,np.array([tangent(tr,[1.,0.])]),guard_fn=lambda:None)
        small_warm=time.perf_counter_ns()-t
        normal=unit(np.random.default_rng([*seed,0]).standard_normal(100))
        initial=(project(y,normal)>0).astype(np.uint8)
        initial_cut=score(a.indptr,a.indices,a.data,initial)
        assert initial_cut==old["initial_cut"]==expected["cut"][0]
        key={"protocol":"E060","graph":GRAPH,"start":0,"method":method,"mode":mode,"repeat":repeat}
        real_warm=0;warm_scan={}
        with tempfile.TemporaryDirectory(prefix="e060-",dir=out) as tmp:
            tmp=Path(tmp)
            if mode=="real_graph_warm":
                t=time.perf_counter_ns()
                warm=timed_path(a,y,None,normal,initial,initial_cut,method,[*seed,1],key,tmp/"warm.npz",SETTINGS,test_rounds=1,mode=mode,scan_stats=warm_scan)
                real_warm=time.perf_counter_ns()-t
                assert len(warm["cut"])==2
                del warm
            stats={}
            data=timed_path(a,y,None,normal,initial,initial_cut,method,[*seed,1],key,tmp/"path.npz",SETTINGS,test_rounds=ROUNDS,mode=mode,scan_stats=stats)
            audit(data,a,initial_cut)
            for k in ("cut","best","directions"):np.testing.assert_array_equal(data[k],expected[k])
            first=np.flatnonzero(data["best"]>initial_cut)
            old_first=np.flatnonzero(expected["best"]>initial_cut)
            row=dict(graph=GRAPH,method=method,mode=mode,repeat=repeat,rounds=ROUNDS,threads=old["threads"],
                     scan_ns=stats["certification_ns"],small_warm_ns=small_warm,real_warm_ns=real_warm,
                     first_round_ns=int(data["wall_ns"][1]),first_improvement_ns=int(data["wall_ns"][first[0]]) if len(first) else None,
                     first_improvement_round=int(first[0]) if len(first) else None,total_ns=int(data["wall_ns"][-1]),
                     historical_first_round_ns=int(expected["wall_ns"][1]),historical_first_improvement_ns=int(expected["wall_ns"][old_first[0]]) if len(old_first) else None,
                     historical_total_ns=int(expected["wall_ns"][-1]),initial_cut=float(initial_cut),best_cut=float(data["best"][-1]),
                     exact_historical_prefix=True,factor_sha256=old["factor_sha256"],graph_sha256=old["graph_sha256"],historical_npz_sha256=old["sha256"],
                     machine=platform.node(),numpy=np.__version__,scipy=scipy.__version__,numba=numba.__version__,python=platform.python_version(),
                     threadpools=threadpool_info())
            np.savez_compressed(prefix.with_suffix(".npz"),**{k:data[k] for k in ("cut","best","wall_ns","cpu_ns","directions","intervals")})
            write(prefix.with_suffix(".json"),row)
            print(json.dumps({k:row[k] for k in ("method","mode","repeat","scan_ns","first_round_ns","first_improvement_ns","total_ns")}),flush=True)
def smoke_test():
    # Exercise the actual checkpoint/log path, not just Python syntax.
    a=sparse.csr_matrix(np.array([[0.,1.],[1.,0.]]))
    y=np.eye(2,dtype=np.float64);normal=unit(np.ones(2))
    initial=np.ones(2,dtype=np.uint8)
    key={"protocol":"E060-smoke","graph":"toy","start":0}
    with tempfile.TemporaryDirectory() as tmp:
        for mode in MODES:
            stats={}
            data=timed_path(a,y,None,normal,initial,0.,"gw",[2026,58,4,0,1],key,Path(tmp)/(mode+".npz"),SETTINGS,test_rounds=1,mode=mode,scan_stats=stats)
            audit(data,a,0.)
            assert len(data["cut"])==2 and stats["certification_ns"]>=0
    print("PASS E060 checkpoint and metadata smoke test",flush=True)

def campaign(archive,out):
    out.mkdir(parents=True,exist_ok=True)
    # Reverse order on replicate 2; each arm in separate Python process.
    for repeat in range(REPEATS):
        for method in METHODS:
            for mode in (MODES if repeat==0 else MODES[::-1]):
                subprocess.run([sys.executable,__file__,"arm","--archive",str(archive),"--out",str(out),"--method",method,"--mode",mode,"--repeat",str(repeat)],check=True)
    rows=[read(out/f"{m}-{mode}-{rep}.json") for m in METHODS for mode in MODES for rep in range(REPEATS)]
    fields=["graph","method","mode","repeat","rounds","threads","scan_ns","small_warm_ns","real_warm_ns","first_round_ns","first_improvement_ns","first_improvement_round","total_ns","historical_first_round_ns","historical_first_improvement_ns","historical_total_ns","initial_cut","best_cut","exact_historical_prefix"]
    with (out/"timings.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
    summary=[]
    for method in METHODS:
        for mode in MODES:
            z=[r for r in rows if r["method"]==method and r["mode"]==mode]
            med=lambda k:float(np.median([r[k] for r in z]))/1e6
            summary.append(dict(method=method,mode=mode,scan_ms=med("scan_ns"),first_round_ms=med("first_round_ns"),ten_round_ms=med("total_ns"),
                first_improvement_ms=med("first_improvement_ns") if all(r["first_improvement_ns"] is not None for r in z) else None))
    write(out/"summary.json",dict(graph=GRAPH,methods=METHODS,conditions=MODES,repeats=REPEATS,rounds=ROUNDS,trajectories=len(rows),source_run=49432165957,
        exact_historical_prefix=all(r["exact_historical_prefix"] for r in rows),source_sha256=sha(Path(__file__)),historical_driver_sha256=sha(Path(e58r.__file__)),summaries=summary,
        caveat="One graph and one fixed initialization; process caches may persist, timings noisy; no cross-cohort speedup inference."))
    lines=["# E060 timing results","","Amazon, frozen EVA rank 100, 2 methods, 3 timing conditions, 2 repetitions, 10 rounds each. All cuts match the archived prefixes.","",
           "| Method | Condition | Scan (ms) | First round (ms) | First improvement (ms) | Ten rounds (ms) |","|---|---|---:|---:|---:|---:|"]
    for r in summary:
        f="not reached" if r["first_improvement_ms"] is None else f'{r["first_improvement_ms"]:.3f}'
        lines.append(f'| {r["method"]} | {r["mode"]} | {r["scan_ms"]:.3f} | {r["first_round_ms"]:.3f} | {f} | {r["ten_round_ms"]:.3f} |')
    lines+=["","Compare original vs preflight_outside to isolate the timing-boundary change, and preflight_outside vs real_graph_warm to estimate warm-up/cache effects. Repeats are not independent graph samples. No change to historical timestamps or terminal statistical analysis."]
    (out/"README.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    print("PASS 12 exact historical prefixes",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("command",choices=["run","arm","test"]);p.add_argument("--archive",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--method",choices=METHODS);p.add_argument("--mode",choices=MODES);p.add_argument("--repeat",type=int);a=p.parse_args()
    if a.command=="test":smoke_test()
    elif a.command=="run":campaign(a.archive,a.out)
    else:run_arm(a.archive,a.out,a.method,a.mode,a.repeat)
