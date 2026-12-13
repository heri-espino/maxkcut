"""E050: production SDP only; concurrent CPU/CUDA multicolor EVA at full prescribed rank."""
from __future__ import annotations
import argparse, hashlib, json, math, os, shutil, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import psutil
from numba import njit, prange, set_num_threads, get_num_threads, config
from scipy import sparse
import experiment047_eva as e47
import experiment048_eva as e48

CFG = Path("configs/experiment050-eva.json")
FILES = ("factor_q16.npy", "factor_scale.npy")
GIB = 2**30

@njit(cache=True)
def coloring(ptr, idx):
    n = len(ptr)-1
    c = np.full(n, -1, np.int32)
    marks = np.full(n+1, -1, np.int32)
    for i in range(n):
        for e in range(ptr[i],ptr[i+1]):
            j=idx[e]
            if c[j]>=0:
                marks[c[j]]=i
        k=0
        while marks[k]==i:
            k+=1
        c[i]=k
    return c

@njit(cache=True)
def valid_coloring(ptr,idx,c):
    for i in range(len(c)):
        for e in range(ptr[i],ptr[i+1]):
            if c[i]==c[idx[e]]:
                return False
    return True

@njit(cache=True, parallel=True, nogil=True)
def cpu_step(ptr,idx,w,q,s,rows):
    p=q.shape[1]
    gains=np.zeros(len(rows),np.float64)
    cosines=np.ones(len(rows),np.float64)
    for z in prange(len(rows)):
        i=rows[z]
        h=np.zeros(p,np.float64)
        for e in range(ptr[i],ptr[i+1]):
            j=idx[e]
            for t in range(p):
                h[t]+=w[e]*float(s[j])*float(q[j,t])
        maximum=0.
        for t in range(p):
            maximum=max(maximum,abs(h[t]))
        if maximum<=1e-15:
            continue
        new=np.empty(p,np.int16)
        nsq=0.
        for t in range(p):
            v=np.rint(-32767.*h[t]/maximum)
            new[t]=np.int16(v)
            nsq+=v*v
        if nsq<=0:
            continue
        scale=np.float32(1./math.sqrt(nsq))
        olddot=0.
        newdot=0.
        cos=0.
        for t in range(p):
            old=float(s[i])*float(q[i,t])
            nxt=float(scale)*float(new[t])
            olddot+=old*h[t]
            newdot+=nxt*h[t]
            cos+=old*nxt
        if newdot<olddot:
            q[i,:]=new
            s[i]=scale
            gains[z]=.5*(olddot-newdot)
            cosines[z]=max(-1.,min(1.,cos))
    return float(gains.sum()),float(cosines.min()) if len(rows) else 1.

cpu_serial = njit(nogil=True)(cpu_step.py_func)

@njit(cache=True, nogil=True)
def pack(ptr,idx,w,rows):
    p=np.zeros(len(rows)+1,np.int64)
    for i in range(len(rows)):
        p[i+1]=p[i]+ptr[rows[i]+1]-ptr[rows[i]]
    j=np.empty(p[-1],np.int32)
    v=np.empty(p[-1],np.float64)
    for i in range(len(rows)):
        lo,hi=ptr[rows[i]],ptr[rows[i]+1]
        j[p[i]:p[i+1]]=idx[lo:hi]
        v[p[i]:p[i+1]]=w[lo:hi]
    return p,j,v

CUDA_FIELD=r"""
extern "C" __global__ void field(const long long* ptr,const int* idx,
    const double* w,const short* q,const float* s,double* h,
    int p,int nr) {
    int i=blockIdx.x;
    if(i>=nr)return;
    for(int t=threadIdx.x;t<p;t+=blockDim.x){
        double v=0;
        for(long long e=ptr[i];e<ptr[i+1];++e){
            int j=idx[e];
            v+=w[e]*(double)s[j]*(double)q[(long long)j*p+t];
        }
        h[(long long)i*p+t]=v;
    }
}
"""

class GPU:
    def __init__(self):
        import cupy as cp
        self.cp=cp
        self.kernel=cp.RawKernel(CUDA_FIELD,"field",options=("--fmad=false",))
        self.kernel.compile()
        free,total=cp.cuda.Device().mem_info
        print("CUDA device:",cp.cuda.runtime.getDeviceProperties(0)["name"],"free",free,"total",total,flush=True)
        # Budget for all device allocations, with a fixed desktop/driver reserve.
        pool_limit=min(12*GIB,max(0,int(free)-2*GIB))
        cp.get_default_memory_pool().set_limit(size=pool_limit)
        self.bytes=min(4*GIB,int(pool_limit*.40))
        if self.bytes<64*2**20:
            raise RuntimeError("Insufficient free VRAM for even streamed batches")
    def step(self,ptr,idx,w,q,s,rows):
        cp=self.cp
        p,j,v=pack(ptr,idx,w,rows)
        # Single high-degree vertices use CPU rather than allocate an unbounded GPU gather.
        # Conservative upper bound including all float64 temporary workspaces.
        estimate=(2*len(j)+96*len(rows))*q.shape[1]+32*len(j)+64*len(rows)
        if estimate > self.bytes:
            if len(rows)>1:
                mid=len(rows)//2
                a,c=self.step(ptr,idx,w,q,s,rows[:mid])
                b,d=self.step(ptr,idx,w,q,s,rows[mid:])
                return a+b,min(c,d)
            return cpu_serial(ptr,idx,w,q,s,rows)
        unique,inv=np.unique(j,return_inverse=True)
        gq=cp.asarray(np.ascontiguousarray(q[unique]))
        gs=cp.asarray(np.ascontiguousarray(s[unique]))
        gp=cp.asarray(p); gj=cp.asarray(inv.astype(np.int32)); gw=cp.asarray(v)
        oldq=cp.asarray(np.ascontiguousarray(q[rows]))
        olds=cp.asarray(np.ascontiguousarray(s[rows]))
        h=cp.empty((len(rows),q.shape[1]),dtype=cp.float64)
        self.kernel((len(rows),),(256,),(gp,gj,gw,gq,gs,h,np.int32(q.shape[1]),np.int32(len(rows))))
        maximum=cp.max(cp.abs(h),axis=1)
        good=maximum>1e-15
        safe=cp.where(good,maximum,1.)
        newq=cp.rint(-32767.*h/safe[:,None]).astype(cp.int16)
        norm=cp.sqrt(cp.sum(newq.astype(cp.float64)**2,axis=1))
        news=(1./cp.where(norm>0,norm,1.)).astype(cp.float32)
        old=oldq.astype(cp.float64)*olds[:,None]
        new=newq.astype(cp.float64)*news[:,None]
        gain=.5*cp.sum((old-new)*h,axis=1)
        accept=good & (norm>0) & (gain>0)
        cosine=cp.where(accept,cp.clip(cp.sum(old*new,axis=1),-1,1),1.)
        # Copy only accepted rows to the backing map. All device work is completed
        # before advancing to the next batch/color.
        mask=cp.asnumpy(accept)
        q[rows[mask]]=cp.asnumpy(newq[accept])
        s[rows[mask]]=cp.asnumpy(news[accept])
        ans=float(cp.sum(cp.where(accept,gain,0.)).get()),float(cp.min(cosine).get())
        return ans

class Hybrid:
    """One GPU worker plus Numba CPU workers on disjoint vertices of a color."""
    def __init__(self, gpu):
        self.gpu=gpu
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="eva-cuda")
        self.gpu_fraction=.5
        self.cpu_rows=0
        self.gpu_rows=0
    def _device(self,ptr,idx,w,q,s,rows):
        start=time.perf_counter()
        if self.gpu is None:  # test-only serial surrogate
            g,c=cpu_serial(ptr,idx,w,q,s,rows)
        else:
            with self.gpu.cp.cuda.Device(0):
                g,c=self.gpu.step(ptr,idx,w,q,s,rows)
        return g,c,max(time.perf_counter()-start,1e-9)
    def step(self,ptr,idx,w,q,s,rows):
        if len(rows)<2:
            self.cpu_rows+=len(rows)
            return cpu_step(ptr,idx,w,q,s,rows)
        work=(ptr[rows+1]-ptr[rows]+1).astype(np.int64)
        cumulative=np.cumsum(work)
        target=(1.-self.gpu_fraction)*float(cumulative[-1])
        cut=max(1,min(len(rows)-1,int(np.searchsorted(cumulative,target,side="left"))+1))
        cr,gr=rows[:cut],rows[cut:]
        future=self.pool.submit(self._device,ptr,idx,w,q,s,gr)
        start=time.perf_counter()
        try:
            cg,cc=cpu_step(ptr,idx,w,q,s,cr)
            ct=max(time.perf_counter()-start,1e-9)
        finally:
            gg,gc,gt=future.result()
        self.cpu_rows+=len(cr);self.gpu_rows+=len(gr)
        # Online scheduling only, not a separate benchmark.
        if len(rows)>=128:
            rc=float(cumulative[cut-1])/ct
            rg=float(cumulative[-1]-cumulative[cut-1])/gt
            fraction=np.clip(rg/(rc+rg),.10,.90)
            self.gpu_fraction=.8*self.gpu_fraction+.2*float(fraction)
        return cg+gg,min(cc,gc)
    def close(self):
        self.pool.shutdown(wait=True)

def memory_guard(q=None,s=None,*,emergency=1*GIB,warning=3*GIB):
    """Use nearly all host RAM; reclaim file-backed pages before failing.
    No former 8 GiB abort or 40 GB process cap. A final OS safety floor remains."""
    available=psutil.virtual_memory().available
    if available>=warning:
        return
    print("Memory reclaim: available",available,"bytes",flush=True)
    if q is not None:
        q.flush()
    if s is not None:
        s.flush()
    e47.trim_process_working_set()
    for _ in range(30):
        available=psutil.virtual_memory().available
        if available>=warning:
            return
        if available>=emergency:
            time.sleep(.2)
        else:
            time.sleep(1)
    if available<emergency:
        raise MemoryError("Available system RAM remained below 1 GiB after flush/trim/wait")

def audit(a,q,s):
    _,objective=e47._compiled_int16_kernels()
    return e47.chunked_quantized_objective(objective,a,q,s,8192,lambda:memory_guard(q,s))

def snapshot(folder,q,s,state):
    # Atomic generation pointer: old snapshot remains valid until new one is complete.
    root=folder/"checkpoints"
    root.mkdir(exist_ok=True)
    target=root/("sweep-%08d"%state["sweeps"])
    staging=root/("staging-%d"%time.time_ns())
    staging.mkdir()
    if shutil.disk_usage(folder).free<sum((folder/f).stat().st_size for f in FILES)+5*GIB:
        shutil.rmtree(staging)
        raise OSError("Not enough disk for a durable checkpoint and 5 GiB reserve")
    for f,arr in zip(FILES,(q,s)):
        arr.flush()
        e47.flush_memmap(folder/f,arr)
        e48.copy_checked(folder/f,staging/f)
    e47.write_json(staging/"state.json",state)
    if target.exists():
        # Same sweep may be written again at finalization; retain an immutable generation.
        target=root/(target.name+"-"+str(time.time_ns()))
    os.replace(staging,target)
    old=e47.read_json(root/"latest.json")["dir"] if (root/"latest.json").is_file() else None
    e47.write_json(root/"latest.json",{"dir":target.name})
    if old and old!=target.name:
        shutil.rmtree(root/old)
    print("Committed snapshot",state["sweeps"],flush=True)

def restore(folder,identity):
    root=folder/"checkpoints"
    if not (root/"latest.json").exists():
        return None
    src=root/e47.read_json(root/"latest.json")["dir"]
    state=e47.read_json(src/"state.json")
    if state["identity"]!=identity:
        raise RuntimeError("E050 checkpoint identity mismatch")
    for f in FILES:
        e48.copy_checked(src/f,folder/f)
    return state

def verified_old(folder,spec):
    if not (folder/"factor.json").is_file():
        return None
    meta=e47.read_json(folder/"factor.json")
    # Verify original receipts and hashes with their recorded identity;
    # new backend gets its own source identity and never mutates the original.
    return e47.verify_factor(folder,spec,meta["identity"],memory_guard=memory_guard)

def run(name,archive,summary,backend):
    settings=e47.read_json(CFG)
    base=e47.read_json(e47.CONFIG)
    spec=next(x for x in base["graphs"] if x["name"]==name)
    home=Path(os.environ["USERPROFILE"])/"maxkcut-archives"
    old48=home/"experiment048"/"snap-recommended-rank-five-hour-v1"/name
    old47=home/"experiment047"/"snap-remaining-ten-40gb-outofcore-v1"/name
    folder=archive/name
    out=summary/name
    folder.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    old=verified_old(old48,spec)
    if old is not None:
        e47.write_json(out/"result.json",{"graph":name,"status":"preserved_e048","factor":old})
        print("Preserved completed E048 factor",name,flush=True)
        return
    for origin in (old48,old47):
        if not (folder/"graph.json").exists():
            e47.copy_verified_graph_from(origin,folder,spec)
    # RGG has an existing E047 factor on the old VM. Never silently restart it.
    if name=="rgg_n_2_22" and not (old47/"factor.json").is_file() and not (folder/"factor.json").is_file() and not (folder/"checkpoints"/"latest.json").is_file():
        e47.write_json(out/"result.json",{"graph":name,"status":"deferred_missing_warm_start","rank":e47.recommended_rank(spec["n"]),"stop_reason":"verified E047 factor must be transferred"})
        print("Deferred RGG: transfer the existing E047 factor first",flush=True)
        return
    a,graph=e47.prepare_graph(spec,folder,archive)
    a=a.tocsr();a.sort_indices()
    rank=e47.recommended_rank(spec["n"])
    if a.shape != (spec["n"],spec["n"]): raise RuntimeError("Graph dimension mismatch")
    identity={"protocol":settings["protocol"],"graph_sha256":graph["csr_file_sha256"],"rank":rank,"seed":2026,"backend":backend,
              "source":e47.sha256_file(Path(__file__)),"config":e47.sha256_file(CFG)}
    if (folder/"factor.json").exists():
        meta=e47.read_json(folder/"factor.json")
        if meta["identity"]!=identity:
            raise RuntimeError("Existing E049 factor identity mismatch")
        if any(e47.sha256_file(folder/f)!=meta["hashes"][f] for f in FILES):
            raise RuntimeError("Existing E049 factor checksum mismatch")
        e47.write_json(out/"result.json",meta)
        e47.copy_small_file(folder/"sweeps.jsonl",out/"sweeps.jsonl")
        return
    colors=coloring(a.indptr,a.indices)
    if not valid_coloring(a.indptr,a.indices,colors):
        raise RuntimeError("Invalid proper coloring")
    order=np.argsort(colors,kind="stable").astype(np.int32)
    counts=np.bincount(colors)
    bounds=np.r_[0,np.cumsum(counts)]
    print("colors",len(counts),"largest",int(counts.max()),"rank",rank,flush=True)
    set_num_threads(min(settings["cpu_threads"],config.NUMBA_NUM_THREADS,os.cpu_count() or 1))
    gpu=None
    if backend!="cpu":
        try:
            gpu=GPU()
        except Exception as exc:
            print("CUDA preflight failed; using parallel CPU:",repr(exc),flush=True)
            if backend in ("gpu","hybrid"):
                raise
    hybrid=Hybrid(gpu) if backend=="hybrid" else None
    mode="hybrid_cpu_cuda" if hybrid else ("gpu_streamed" if gpu else "cpu_parallel")
    state=restore(folder,identity)
    if state is None:
        factor_bytes=2*spec["n"]*rank+4*spec["n"]
        if shutil.disk_usage(folder).free < 3*factor_bytes+5*GIB:
            raise OSError("Insufficient disk for factor and two checkpoint generations")
        old=verified_old(old47,spec)
        q=np.lib.format.open_memmap(folder/FILES[0],mode="w+",dtype=np.int16,shape=(spec["n"],rank))
        s=np.lib.format.open_memmap(folder/FILES[1],mode="w+",dtype=np.float32,shape=(spec["n"],))
        if old:
            oq=np.load(old47/FILES[0],mmap_mode="r");oscale=np.load(old47/FILES[1],mmap_mode="r")
            for lo in range(0,len(q),2048):
                q[lo:lo+2048]=oq[lo:lo+2048];s[lo:lo+2048]=oscale[lo:lo+2048]
                memory_guard(q,s)
            del oq,oscale
        else:
            e47.encode_initial_rows(q,s,np.random.default_rng(2026),512,32767,lambda:memory_guard(q,s))
        val=audit(a,q,s)
        state={"identity":identity,"sweeps":0,"objective":val,"history":[val],"elapsed_seconds":0.,"baseline_sha":old["factor_sha256"] if old else None}
        snapshot(folder,q,s,state)
    else:
        q=np.load(folder/FILES[0],mmap_mode="r+");s=np.load(folder/FILES[1],mmap_mode="r+")
    # Keep log append-only, but do not confuse abandoned trajectories with committed ones.
    log=folder/"sweeps.jsonl"
    if log.exists():
        os.replace(log,folder/("previous-%d.jsonl"%time.time_ns()))
    elapsed0=float(state["elapsed_seconds"]);start=time.monotonic()
    last_snap=elapsed0
    history=list(state["history"])
    val=float(state["objective"])
    reason="sweep_limit"
    for t in range(int(state["sweeps"])+1,settings["max_sweeps"]+1):
        gain=0.;cos=1.
        for c in range(len(counts)):
            for lo in range(int(bounds[c]),int(bounds[c+1]),settings["batch_rows"]):
                rows=order[lo:min(lo+settings["batch_rows"],int(bounds[c+1]))]
                step=hybrid.step if hybrid else (gpu.step if gpu else cpu_step)
                g,k=step(a.indptr,a.indices,a.data,q,s,rows)
                gain+=g;cos=min(cos,k)
                memory_guard(q,s)
        val+=gain
        angle=float(np.arccos(np.clip(cos,-1,1)))
        elapsed=elapsed0+time.monotonic()-start
        history.append(val)
        window=settings["window"]
        rel=(history[-1]-history[-1-window])/max(1.,abs(history[-1-window])) if len(history)>window else None
        stop=(t>=settings["min_sweeps"] and (angle<settings["angular_tolerance"] or (rel is not None and 0<=rel<=settings["relative_tolerance"])))
        time_stop=elapsed>=settings["time_seconds"]
        due=elapsed-last_snap>=settings["snapshot_seconds"] or stop or time_stop or t==settings["max_sweeps"]
        if due:
            exact=audit(a,q,s)
            if not np.isclose(exact,val,rtol=1e-8,atol=1e-5):
                raise ArithmeticError(f"Incremental objective {val} != audited {exact}")
            val=exact;history[-1]=exact
        state.update(sweeps=t,objective=val,history=history,elapsed_seconds=elapsed,max_angle=angle,relative_window=rel,backend=mode)
        if hybrid:
            state.update(cpu_rows=hybrid.cpu_rows,gpu_assigned_rows=hybrid.gpu_rows,gpu_fraction=hybrid.gpu_fraction)
        with log.open("a",encoding="utf-8") as f:
            f.write(json.dumps({k:v for k,v in state.items() if k not in ("history","identity")})+"\n")
        print(f"{name} {mode} sweep={t} objective={val:.9f} angle={angle:.6g} relative_window={rel} elapsed={elapsed:.1f}s RAM={psutil.virtual_memory().available} CPU_rows={state.get('cpu_rows')} GPU_assigned_rows={state.get('gpu_assigned_rows')}",flush=True)
        if due:
            snapshot(folder,q,s,state);last_snap=elapsed
        if stop:
            reason="angular_convergence" if angle<settings["angular_tolerance"] else "objective_window"
            break
        if time_stop:
            reason="time_target";break
    if hybrid: hybrid.close()
    final=e47.independent_quantized_objective(a,q,s,edge_block=512,memory_guard=lambda:memory_guard(q,s))
    if not np.isclose(final,val,rtol=1e-8,atol=1e-5):
        raise ArithmeticError("Final independent objective audit failed")
    error=e47.validate_quantized_rows(q,s,block_rows=512,memory_guard=lambda:memory_guard(q,s))
    for f,arr in zip(FILES,(q,s)):
        e47.flush_memmap(folder/f,arr)
    hashes={f:e47.sha256_file(folder/f) for f in FILES}
    meta={"graph":name,"status":"computed","converged":reason in ("angular_convergence","objective_window"),"identity":identity,"graph_meta":graph,"rank":rank,"state":state,
          "objective":final,"max_unit_norm_error":error,"hashes":hashes,"stop_reason":reason,"backend":mode,
          "cpu_threads":get_num_threads(),"factor_sha256":e47.pair_sha256(*(folder/f for f in FILES))}
    e47.write_json(folder/"factor.json",meta);e47.write_json(out/"result.json",meta)
    e47.copy_small_file(log,out/"sweeps.jsonl")
    # Keep the latest checkpoint and full factor for future continuation.
    print(json.dumps({k:v for k,v in meta.items() if k!="state"}),flush=True)

def test(backend):
    set_num_threads(min(4,config.NUMBA_NUM_THREADS))
    rng=np.random.default_rng(2026)
    for signed in (False,True):
        raw=rng.integers(0,2,(21,21));raw=np.triu(raw,1);raw=raw+raw.T
        if signed:
            raw[0,1]=raw[1,0]=-1
        a=sparse.csr_matrix(raw,dtype=np.float64)
        c=coloring(a.indptr,a.indices)
        assert valid_coloring(a.indptr,a.indices,c)
        y=rng.normal(size=(21,7));y/=np.linalg.norm(y,axis=1)[:,None]
        q=np.rint(y/np.max(np.abs(y),axis=1)[:,None]*32767).astype(np.int16)
        s=(1./np.linalg.norm(q.astype(np.float64),axis=1)).astype(np.float32)
        gpu=GPU() if backend=="gpu" else None
        for _ in range(4):
            for k in range(c.max()+1):
                rows=np.flatnonzero(c==k).astype(np.int32)
                before=e47.independent_quantized_objective(a,q,s)
                qref=q.copy();sref=s.copy()
                gain,cos=cpu_step(a.indptr,a.indices,a.data,qref,sref,rows)
                if gpu:
                    gg,cc=gpu.step(a.indptr,a.indices,a.data,q,s,rows)
                    assert np.isclose(gg,gain,atol=1e-7)
                    assert np.allclose(q.astype(float)*s[:,None],qref.astype(float)*sref[:,None],atol=1e-6)
                else:
                    q,s=qref,sref
                after=e47.independent_quantized_objective(a,q,s)
                assert after>=before-1e-9 and np.isclose(after-before,gain,atol=1e-8)
                e47.validate_quantized_rows(q,s)
    print("PASS proper coloring, monotonic gain, unit norms, signed edges, backend",backend,flush=True)

def test_hybrid(use_gpu):
    set_num_threads(min(4,config.NUMBA_NUM_THREADS))
    # Bipartite signed graph with independent groups containing multiple vertices.
    rng=np.random.default_rng(50)
    cross=rng.integers(-1,2,(12,12)).astype(np.float64)
    raw=np.zeros((24,24));raw[:12,12:]=cross;raw[12:,:12]=cross.T
    a=sparse.csr_matrix(raw)
    c=coloring(a.indptr,a.indices);assert valid_coloring(a.indptr,a.indices,c)
    p=e47.recommended_rank(len(c));assert p==math.ceil(math.sqrt(2*(len(c)+1)))
    y=rng.normal(size=(len(c),p))
    q=np.rint(y/np.max(np.abs(y),axis=1)[:,None]*32767).astype(np.int16)
    s=(1./np.linalg.norm(q.astype(np.float64),axis=1)).astype(np.float32)
    hybrid=Hybrid(GPU() if use_gpu else None)
    try:
        for _ in range(4):
            for k in range(c.max()+1):
                rows=np.flatnonzero(c==k).astype(np.int32)
                before=e47.independent_quantized_objective(a,q,s)
                qr=q.copy();sr=s.copy()
                ref,_=cpu_step(a.indptr,a.indices,a.data,qr,sr,rows)
                g,_=hybrid.step(a.indptr,a.indices,a.data,q,s,rows)
                after=e47.independent_quantized_objective(a,q,s)
                assert np.isclose(g,ref,atol=1e-7)
                assert np.isclose(after-before,g,atol=1e-8) and after>=before-1e-9
                np.testing.assert_allclose(q.astype(float)*s[:,None],qr.astype(float)*sr[:,None],atol=1e-6)
                e47.validate_quantized_rows(q,s)
        assert hybrid.cpu_rows>0 and hybrid.gpu_rows>0
    finally:
        hybrid.close()
    print("PASS concurrent independent-color updates, prescribed rank, objective audit",use_gpu,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["test","factor"])
    p.add_argument("--graph")
    p.add_argument("--archive",type=Path)
    p.add_argument("--summary",type=Path)
    p.add_argument("--backend",choices=["hybrid","gpu","cpu"],default="hybrid")
    x=p.parse_args()
    if x.command=="test":
        test("gpu" if x.backend in ("gpu","hybrid") else "cpu")
        test_hybrid(x.backend in ("gpu","hybrid"))
    else:
        run(x.graph,x.archive,x.summary,x.backend)
