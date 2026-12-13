"""Continue frozen E043 float64 and E047 scaled-int16 factors; SDP only."""
from __future__ import annotations
import argparse, hashlib, json, math, os, platform, shutil, time
from pathlib import Path
import numpy as np
import psutil
from scipy import sparse
from numba import njit, prange, config, set_num_threads, get_num_threads
from threadpoolctl import threadpool_limits
import experiment043_snap as e43
import experiment047_eva as e47
import experiment048_eva as e48
import experiment050_eva as e50

CFG=Path("configs/experiment051-eva.json")
GIB=2**30

@njit(parallel=True,nogil=True,cache=True)
def float_step(ptr,idx,w,y,rows):
    p=y.shape[1]
    gains=np.zeros(len(rows),np.float64)
    cos=np.ones(len(rows),np.float64)
    for z in prange(len(rows)):
        i=rows[z]
        h=np.zeros(p,np.float64)
        for e in range(ptr[i],ptr[i+1]):
            j=idx[e]
            for t in range(p):
                h[t]+=w[e]*y[j,t]
        norm=0.
        dot=0.
        for t in range(p):
            norm+=h[t]*h[t]
            dot+=y[i,t]*h[t]
        norm=math.sqrt(norm)
        if norm<=1e-15:
            continue
        gain=.5*(dot+norm)
        if gain>0:
            cos[z]=max(-1.,min(1.,-dot/norm))
            for t in range(p):
                y[i,t]=-h[t]/norm
            gains[z]=gain
    return float(gains.sum()),float(cos.min()) if len(rows) else 1.

def guard(arrays=()):
    # File-backed arrays, not an artificial 40 GB cap; protect other users/OS.
    if psutil.virtual_memory().available >= 5*GIB: return
    for a in arrays: a.flush()
    e47.trim_process_working_set()
    for _ in range(20):
        if psutil.virtual_memory().available >= 5*GIB: return
        time.sleep(.5)
    if psutil.virtual_memory().available < 2*GIB:
        raise MemoryError("System RAM below 2 GiB after reclaim")

def float_audit(a,y):
    upper=sparse.triu(a,k=1,format="coo")
    total=0.
    for lo in range(0,len(upper.data),512):
        sl=slice(lo,lo+512)
        dots=np.einsum("ij,ij->i",y[upper.row[sl]],y[upper.col[sl]])
        total+=float(.5*np.dot(upper.data[sl],1.-dots))
    return total

def norms(arrays):
    if len(arrays)==2:
        return e47.validate_quantized_rows(*arrays,block_rows=512,memory_guard=lambda:guard(arrays))
    y=arrays[0]; err=0.
    for lo in range(0,len(y),1024):
        b=y[lo:lo+1024]
        err=max(err,float(np.max(np.abs(np.linalg.norm(b,axis=1)-1.))))
        if not np.isfinite(b).all(): raise ArithmeticError("Nonfinite embedding")
        guard(arrays)
    if err>1e-6: raise ArithmeticError("Unit norm error")
    return err

def audit(a,arrays):
    if len(arrays)==2:
        return e47.independent_quantized_objective(a,*arrays,edge_block=512,memory_guard=lambda:guard(arrays))
    return float_audit(a,arrays[0])

def snapshot(folder,files,arrays,state):
    root=folder/"checkpoints";root.mkdir(exist_ok=True)
    if shutil.disk_usage(folder).free<sum((folder/f).stat().st_size for f in files)+5*GIB:
        raise OSError("Not enough disk for durable checkpoint")
    tmp=root/("stage-"+str(time.time_ns()));tmp.mkdir()
    hashes={}
    for f,arr in zip(files,arrays):
        e47.flush_memmap(folder/f,arr)
        hashes[f]=e48.copy_checked(folder/f,tmp/f)
    e47.write_json(tmp/"state.json",state)
    e47.write_json(tmp/"hashes.json",hashes)
    target=root/("sweep-%08d-%d"%(state["sweeps"],time.time_ns()))
    os.replace(tmp,target)
    prev=e47.read_json(root/"latest.json")["dir"] if (root/"latest.json").exists() else None
    e47.write_json(root/"latest.json",{"dir":target.name})
    if prev and prev!=target.name: shutil.rmtree(root/prev)
    print("Committed snapshot",state["sweeps"],flush=True)

def restore(folder,files,identity):
    root=folder/"checkpoints"
    if not (root/"latest.json").is_file():return None
    src=root/e47.read_json(root/"latest.json")["dir"]
    state=e47.read_json(src/"state.json")
    if state["identity"]!=identity:raise RuntimeError("Checkpoint identity mismatch")
    hashes=e47.read_json(src/"hashes.json")
    for f in files:e48.copy_checked(src/f,folder/f,hashes[f])
    return state

def run(name,archive,summary,backend):
    cfg=e47.read_json(CFG);base=cfg["baselines"][name]
    quant=name=="rgg_n_2_22"
    home=Path(os.environ["USERPROFILE"])/"maxkcut-archives"
    old=(home/"experiment047"/"snap-remaining-ten-40gb-outofcore-v1"/name if quant else home/"experiment043"/"snap-recommended-rank-v1"/name)
    spec=next(x for x in e47.read_json(e47.CONFIG)["graphs"] if x["name"]==name) if quant else e43.graph_spec(name)
    rank=e47.recommended_rank(spec["n"])
    if rank!=base["rank"]:raise RuntimeError("Rank mismatch")
    folder=archive/name;out=summary/name
    folder.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    meta=e47.read_json(old/"factor.json")
    if meta["rank"]!=rank or meta["factor_sha256"]!=base["factor_sha256"]:raise RuntimeError("Pinned baseline mismatch")
    if not np.isclose(meta["eva"]["objective"],base["objective"],rtol=1e-12,atol=1e-7):raise RuntimeError("Pinned objective mismatch")
    if meta["eva"]["sweeps"]!=base["sweeps"] or not np.isclose(meta["eva"]["elapsed_seconds"],base["elapsed_seconds"]):raise RuntimeError("Pinned baseline timing mismatch")
    if quant:
        e47.verify_factor(old,spec,meta["identity"],memory_guard=guard)
        files=("factor_q16.npy","factor_scale.npy")
        if tuple(meta["factor_files"][k] for k in ("vectors","scales"))!=files:raise RuntimeError("Unexpected quantized file names")
        old_hashes={files[0]:meta["factor_file_sha256s"]["vectors"],files[1]:meta["factor_file_sha256s"]["scales"]}
    else:
        files=("factor.npy",)
        if e47.sha256_file(old/"factor.npy")!=base["factor_sha256"] or e47.sha256_file(old/"eva.npz")!=base["checkpoint_sha256"]:raise RuntimeError("E043 factor/checkpoint SHA mismatch")
        old_hashes={files[0]:base["factor_sha256"]}
    graph=e47.read_json(old/"graph.json")
    if graph!=meta["graph"] or graph["spec"]!=spec:raise RuntimeError("Baseline graph identity mismatch")
    if not quant and (graph["csr_file_sha256"]!=base["graph_sha256"] or graph["source_sha256"]!=base["source_sha256"]):raise RuntimeError("Pinned graph hash mismatch")
    if not e47.copy_verified_graph_from(old,folder,spec):raise RuntimeError("Missing verified graph")
    a=sparse.load_npz(folder/"graph.npz").tocsr();a.sort_indices()
    if a.shape!=(spec["n"],spec["n"]) or a.nnz!=2*spec["m"]:raise RuntimeError("Graph dimensions mismatch")
    if not quant and backend!="cpu":raise RuntimeError("Float64 continuation uses CPU only")
    identity={"protocol":cfg["protocol"],"rank":rank,"graph_sha256":graph["csr_file_sha256"],"baseline_sha":base["factor_sha256"],"backend":backend,"machine":platform.node(),"source_sha256":e47.sha256_file(Path(__file__)),"config_sha256":e47.sha256_file(CFG),"e050_sha256":e47.sha256_file(Path(e50.__file__))}
    final_path=folder/"factor.json"
    if final_path.exists():
        m=e47.read_json(final_path)
        if m["identity"]!=identity or any(e47.sha256_file(folder/f)!=m["hashes"][f] for f in files):raise RuntimeError("Final factor mismatch")
        for f in ("factor.json","sweeps.jsonl","baseline.json"):shutil.copy2(folder/f,out/f)
        return
    c=e50.coloring(a.indptr,a.indices)
    if not e50.valid_coloring(a.indptr,a.indices,c):raise RuntimeError("Invalid coloring")
    order=np.argsort(c,kind="stable").astype(np.int32)
    bounds=np.r_[0,np.cumsum(np.bincount(c))]
    del c
    set_num_threads(min(cfg["threads"],config.NUMBA_NUM_THREADS,os.cpu_count() or 1))
    hybrid=e50.Hybrid(e50.GPU()) if backend=="hybrid" else None
    print("Production warm start",name,"rank",rank,"backend",backend,"threads",get_num_threads(),flush=True)
    state=restore(folder,files,identity)
    if state is None:
        need=3*sum((old/f).stat().st_size for f in files)+5*GIB
        if shutil.disk_usage(folder).free<need:raise OSError("Insufficient free disk for factor and two snapshots")
        for f in files:e48.copy_checked(old/f,folder/f,old_hashes[f])
    arrays=tuple(np.load(folder/f,mmap_mode="r+") for f in files)
    if arrays[0].shape!=(spec["n"],rank):raise RuntimeError("Embedding shape mismatch")
    if quant and (arrays[0].dtype!=np.int16 or arrays[1].dtype!=np.float32):raise RuntimeError("Quantized dtype mismatch")
    if not quant and arrays[0].dtype!=np.float64:raise RuntimeError("Float64 dtype mismatch")
    err=norms(arrays);val=audit(a,arrays)
    if state is None:
        if not np.isclose(val,base["objective"],rtol=1e-8,atol=1e-5):raise ArithmeticError("Independent baseline objective mismatch")
        state={"identity":identity,"sweeps":base["sweeps"],"objective":val,"elapsed_seconds":base["elapsed_seconds"],"history":[val],"new_sweeps":0}
        e47.write_json(folder/"baseline.json",base)
        snapshot(folder,files,arrays,state)
    elif not np.isclose(val,state["objective"],rtol=1e-8,atol=1e-5):raise ArithmeticError("Restored objective mismatch")
    history=list(state["history"]);start=time.monotonic();elapsed0=state["elapsed_seconds"];last_snap=elapsed0
    reason="sweep_limit"
    log=folder/"sweeps.jsonl"
    if log.exists():
        # Keep only committed prefix; preserve interrupted tail separately.
        previous=log.read_text().splitlines()
        os.replace(log,folder/("previous-%d.jsonl"%time.time_ns()))
        with log.open("w",encoding="utf8") as f:
            for line in previous:
                try:
                    if json.loads(line)["sweeps"]<=state["sweeps"]:f.write(line+"\n")
                except (ValueError,KeyError):pass
    try:
        for t in range(state["sweeps"]+1,cfg["max_sweeps"]+1):
            gain=0.;cos=1.
            for left,right in zip(bounds[:-1],bounds[1:]):
                for lo in range(int(left),int(right),cfg["batch_rows"]):
                    rows=order[lo:min(lo+cfg["batch_rows"],int(right))]
                    step=hybrid.step if hybrid else (e50.cpu_step if quant else float_step)
                    g,k=step(a.indptr,a.indices,a.data,*arrays,rows)
                    gain+=g;cos=min(cos,k)
                guard(arrays)
            val+=gain;history.append(val)
            elapsed=elapsed0+time.monotonic()-start
            angle=float(np.arccos(np.clip(cos,-1,1)))
            window=cfg["window"];rel=(history[-1]-history[-1-window])/max(1.,abs(history[-1-window])) if len(history)>window else None
            new=t-base["sweeps"]
            converged=new>=cfg["min_sweeps"] and (angle<cfg["angular_tolerance"] or (rel is not None and 0<=rel<=cfg["relative_tolerance"]))
            stop=converged or elapsed>=cfg["time_seconds"] or t==cfg["max_sweeps"]
            due=elapsed-last_snap>=cfg["snapshot_seconds"] or stop
            if due:
                exact=audit(a,arrays)
                if not np.isclose(exact,val,rtol=1e-8,atol=1e-5):raise ArithmeticError("Incremental objective audit failed")
                val=exact;history[-1]=exact
            state.update(sweeps=t,new_sweeps=new,objective=val,elapsed_seconds=elapsed,max_angle=angle,relative_window=rel,history=history)
            if hybrid:state.update(cpu_rows=hybrid.cpu_rows,gpu_assigned_rows=hybrid.gpu_rows,gpu_fraction=hybrid.gpu_fraction)
            receipt={k:v for k,v in state.items() if k not in ("identity","history")}
            with log.open("a",encoding="utf8") as f:f.write(json.dumps(receipt)+"\n")
            print(name,"sweep",t,"objective",val,"angle",angle,"rel",rel,"elapsed",elapsed,"available RAM",psutil.virtual_memory().available,flush=True)
            if due:snapshot(folder,files,arrays,state);last_snap=elapsed
            if stop:
                reason=("angular_convergence" if angle<cfg["angular_tolerance"] else "objective_window") if converged else ("time_target" if elapsed>=cfg["time_seconds"] else "sweep_limit")
                break
    finally:
        if hybrid:hybrid.close()
        if log.exists():shutil.copy2(log,out/"sweeps.jsonl")
    final=audit(a,arrays);err=norms(arrays)
    if not np.isclose(final,val,rtol=1e-8,atol=1e-5):raise ArithmeticError("Final objective audit failed")
    for f,arr in zip(files,arrays):e47.flush_memmap(folder/f,arr)
    hashes={f:e47.sha256_file(folder/f) for f in files}
    m={"graph":name,"rank":rank,"storage":"row_scaled_int16" if quant else "float64","status":"computed","identity":identity,"graph_meta":graph,"objective":final,"state":state,"baseline":base,"max_unit_norm_error":err,"hashes":hashes,"factor_sha256":e47.pair_sha256(*(folder/f for f in files)) if quant else hashes[files[0]],"factor_files":{"vectors":files[0],"scales":files[1] if quant else None},"stop_reason":reason,"converged":reason in ("angular_convergence","objective_window"),"backend":backend,"cpu_threads":get_num_threads()}
    e47.write_json(final_path,m)
    for f in ("factor.json","sweeps.jsonl","baseline.json"):shutil.copy2(folder/f,out/f)
    print(json.dumps({k:v for k,v in m.items() if k!="state"}),flush=True)

def test(backend):
    import tempfile
    set_num_threads(min(4,config.NUMBA_NUM_THREADS))
    rng=np.random.default_rng(51)
    b=rng.integers(-1,2,(8,8)).astype(float);raw=np.zeros((16,16));raw[:8,8:]=b;raw[8:,:8]=b.T
    a=sparse.csr_matrix(raw);p=e47.recommended_rank(16)
    y=rng.normal(size=(16,p));y/=np.linalg.norm(y,axis=1)[:,None]
    c=e50.coloring(a.indptr,a.indices);assert e50.valid_coloring(a.indptr,a.indices,c)
    for _ in range(4):
        for k in range(c.max()+1):
            rows=np.flatnonzero(c==k).astype(np.int32);before=float_audit(a,y)
            g,_=float_step(a.indptr,a.indices,a.data,y,rows)
            after=float_audit(a,y)
            assert after>=before-1e-9 and np.isclose(after-before,g,atol=1e-9)
            np.testing.assert_allclose(np.linalg.norm(y,axis=1),1,atol=1e-12)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);f="factor.npy";np.save(d/f,y);arr=np.load(d/f,mmap_mode="r+")
        state={"identity":{"test":True},"sweeps":1}
        snapshot(d,(f,),(arr,),state);arr[:]=0;arr.flush();del arr
        assert restore(d,(f,),state["identity"])==state
        np.testing.assert_array_equal(np.load(d/f),y)
    e50.test_hybrid(backend=="hybrid")
    print("PASS Float64 monotonicity, immutable checkpoint recovery and hybrid correctness",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["test","factor"])
    p.add_argument("--graph");p.add_argument("--archive",type=Path);p.add_argument("--summary",type=Path)
    p.add_argument("--backend",choices=["cpu","hybrid"],default="cpu")
    x=p.parse_args()
    with threadpool_limits(limits=1):
        if x.command=="test":test(x.backend)
        else:run(x.graph,x.archive,x.summary,x.backend)
