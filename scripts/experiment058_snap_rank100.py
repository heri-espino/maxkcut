"""E058: fixed-rank Float64 EVA, durable per-rank checkpoints and GW baseline."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, shutil, time, traceback
from pathlib import Path
import numpy as np
import psutil
from scipy import sparse
from threadpoolctl import threadpool_limits
import experiment042_snap as graphio
import experiment042_eva as solver

CFG=Path("configs/experiment058-snap-rank100.json")
GIB=2**30

def write_json(path, obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,indent=2,sort_keys=True),encoding="utf8")
    os.replace(tmp,path)

def checkpoint(path, y, state, rng):
    # Uncompressed, atomic; never modify an earlier experiment's files.
    tmp=path.with_suffix(".writing.npz")
    with tmp.open("wb") as f:
        np.savez(f,vectors=y,metadata=np.array(json.dumps({**state,"rng_state":rng.bit_generator.state})))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,path)

def load_graph(spec, root):
    name=spec["name"]
    candidates=[root.parent.parent/"experiment057"/"great-britain-hybrid-v1"/name,
                root.parent.parent/"experiment041"/"snap-rounding-v1"/name,
                root/"graphs"/name]
    for folder in candidates:
        meta=folder/"graph.json"
        if not meta.is_file(): continue
        info=graphio.read(meta)
        saved={k:v for k,v in info["spec"].items() if k!="storage"}
        if saved!=spec: continue
        if not all((folder/f).is_file() for f in ("source.mat","graph.npz")): continue
        if graphio.digest(folder/"source.mat")!=info["source_sha256"] or graphio.digest(folder/"graph.npz")!=info["csr_file_sha256"]:
            continue
        a=sparse.load_npz(folder/"graph.npz")
        break
    else:
        folder=candidates[-1];folder.mkdir(parents=True,exist_ok=True)
        a,info=graphio.fetch_graph(spec,folder)
    if a.shape!=(spec["n"],spec["n"]) or a.nnz!=2*spec["m"] or not np.all(a.data==1) or np.any(a.diagonal()) or (a-a.T).nnz:
        raise ValueError("Graph identity or unweighted symmetric CSR validation failed")
    return a,info

def gw(a,y,seed,starts):
    rng=np.random.default_rng(seed)
    dirs=rng.standard_normal((y.shape[1],starts))
    # One shared fixed factor, independent Gaussian normals, bounded workspace.
    labels=np.empty((len(y),starts),dtype=np.bool_)
    for i in range(0,len(y),16384):
        labels[i:i+16384]=y[i:i+16384]@dirs>=0
    scores=np.zeros(starts,dtype=np.int64)
    for i in range(0,a.shape[0],8192):
        b=a[i:i+8192].tocoo()
        ii=b.row+i; jj=b.col; mask=ii<jj
        ii,jj=ii[mask],jj[mask]
        for j in range(0,len(ii),65536):
            scores+=np.count_nonzero(labels[ii[j:j+65536]]!=labels[jj[j:j+65536]],axis=0)
    best=int(np.argmax(scores))
    # Separate CSR evaluation of the winning feasible partition.
    x=labels[:,best]; audit=0
    for i in range(0,a.shape[0],8192):
        b=a[i:i+8192].tocoo()
        audit+=int(np.count_nonzero(x[b.row+i]!=x[b.col]))
    if audit!=2*int(scores[best]): raise ArithmeticError("GW cut audit failed")
    return scores,np.packbits(x)

def test():
    a=sparse.csr_matrix(np.array([[0,1,1],[1,0,1],[1,1,0]],dtype=float))
    solver.vector_objective=graphio.chunked_objective
    y,state=solver.solve_eva_numba(a,rank=2,seed=2026,max_sweeps=5,checkpoint_every=1)
    assert np.isclose(state["objective"],graphio.chunked_objective(a,y))
    scores,_=gw(a,y,99,30)
    assert np.all(scores<=2) and np.max(scores)==2
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"test.npz"
        checkpoint(p,y,state,np.random.default_rng(2))
        z,s=solver.load_eva_factor(p)
        assert np.array_equal(y,z) and s["sweeps"]==state["sweeps"]
    print("PASS sequential EVA, atomic checkpoint and independently audited GW")

def run_one(spec,rank,root,out,cfg):
    name=spec["name"]
    folder=root/name/f"p{rank}";folder.mkdir(parents=True,exist_ok=True)
    dest=out/name/f"p{rank}";dest.mkdir(parents=True,exist_ok=True)
    f=folder/"eva.npz"; receipt=folder/"result.json"
    if receipt.is_file():
        old=graphio.read(receipt)
        if old["factor_sha256"]!=graphio.digest(f): raise ValueError("Frozen factor hash mismatch")
        shutil.copy2(receipt,dest/"result.json")
        shutil.copy2(folder/"sweeps.jsonl",dest/"sweeps.jsonl")
        return
    factor_bytes=spec["n"]*rank*8
    ram=psutil.virtual_memory().available; disk=shutil.disk_usage(folder).free
    need_ram=int(1.5*factor_bytes)+256*spec["n"]+160*spec["m"]+2*GIB
    need_disk=2*factor_bytes+5*GIB
    pre=dict(graph=name,rank=rank,available_ram=ram,required_ram=need_ram,free_disk=disk,required_disk=need_disk)
    write_json(dest/"preflight.json",pre)
    if ram<need_ram or disk<need_disk: raise RuntimeError("Resource guard; no old archive deletion")
    a,graph=load_graph(spec,root)
    solver.vector_objective=graphio.chunked_objective
    solver._write_checkpoint=checkpoint
    def on_sweep(state):
        with (folder/"sweeps.jsonl").open("a",encoding="utf8") as log: log.write(json.dumps(state)+"\n")
        if state["sweeps"]%cfg["checkpoint_every"]==0:
            print(name,rank,state["sweeps"],state["objective"],state["elapsed_seconds"],flush=True)
    start=time.monotonic()
    with threadpool_limits(limits=1):
        y,state=solver.solve_eva_numba(a,rank=rank,seed=cfg["eva_seed"],tolerance=cfg["angular_tolerance"],
            max_sweeps=10000,checkpoint_path=f,checkpoint_every=cfg["checkpoint_every"],
            time_target_seconds=cfg["time_seconds"],on_sweep=on_sweep)
        exact=graphio.chunked_objective(a,y)
        if not np.isclose(exact,state["objective"],rtol=1e-8,atol=1e-5): raise ArithmeticError("Objective audit failed")
        for i in range(0,len(y),8192):
            if not np.allclose(np.linalg.norm(y[i:i+8192],axis=1),1,rtol=0,atol=1e-6): raise ArithmeticError("Unit norm audit failed")
    elapsed=time.monotonic()-start
    with threadpool_limits(limits=4):
        scores,best=gw(a,y,cfg["rounding_seed"],cfg["gw_starts"])
    np.save(folder/"gw-best-packed.npy",best)
    res=dict(protocol=cfg["protocol"],graph=name,rank=rank,n=spec["n"],m=spec["m"],reference=spec["reference"],
             source_graph_sha256=graph["source_sha256"],graph_csr_file_sha256=graph["csr_file_sha256"],
             eva_seed=cfg["eva_seed"],state=state,objective_audit=exact,solver_wall_seconds_this_attempt=elapsed,
             gw_seed=cfg["rounding_seed"],gw_scores=scores.tolist(),gw_best=int(scores.max()),
             gw_mean=float(scores.mean()),gw_median=float(np.median(scores)),factor_sha256=graphio.digest(f),
             factor_path=str(f),factor_bytes=factor_bytes,source_commit=os.getenv("GITHUB_SHA"),machine=platform.node(),
             numpy=np.__version__,python=platform.python_version(),
             stop="converged" if state["converged"] else ("sweep_limit" if state["sweeps"]>=10000 else "checkpoint_after_time_target"))
    write_json(receipt,res);shutil.copy2(receipt,dest/"result.json")
    shutil.copy2(folder/"sweeps.jsonl",dest/"sweeps.jsonl")
    print(json.dumps(res),flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["test","run"])
    p.add_argument("--archive",type=Path);p.add_argument("--summary",type=Path)
    args=p.parse_args()
    if args.command=="test":test();return
    if platform.node().upper()!="PCAG103A-15" or os.getenv("RUNNER_NAME","").lower()!="action-runner-maxkut":raise RuntimeError("Wrong runner")
    cfg=graphio.read(CFG);specs={s["name"]:s for s in graphio.read(Path("configs/experiment041-snap.json"))["graphs"]}
    args.archive.mkdir(parents=True,exist_ok=True);args.summary.mkdir(parents=True,exist_ok=True)
    failures=[]
    for name,rank in cfg["jobs"]:
        try:run_one(specs[name],rank,args.archive,args.summary,cfg)
        except Exception as exc:
            traceback.print_exc()
            failures.append(dict(graph=name,rank=rank,error=repr(exc)))
            write_json(args.summary/"failures.json",failures)
    write_json(args.summary/"coverage.json",dict(requested=len(cfg["jobs"]),failed=failures))
    if failures:raise SystemExit(1)
if __name__=="__main__":main()
