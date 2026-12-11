"""E052: exact batched hyperplane sweep, five paired rounding methods, frozen EVA."""
from __future__ import annotations
import argparse, csv, json, math, os, platform, shutil, time
from pathlib import Path
import numpy as np
import psutil
from scipy import sparse
from numba import njit, prange, set_num_threads, get_num_threads, config
from threadpoolctl import threadpool_limits
import experiment047_eva as e47
import experiment043_snap as e43
import experiment038_patience300 as e38
import experiment036_inertia_guided as e36
import experiment052_projection as proj
from experiment038_prepared_sweep import prepare

CFG=Path("configs/experiment052-rounding.json")
GIB=2**30

def unit(x):
    n=np.linalg.norm(x)
    if not np.isfinite(n) or n<=1e-13:raise ValueError("Degenerate direction")
    return x/n

def tangent(r,z):
    v=z-(z@r)*r
    if np.linalg.norm(v)<=1e-13:
        v=np.zeros_like(r);v[np.argmin(np.abs(r))]=1.;v-=v@r*r
    return unit(v)

@njit(cache=True,nogil=True)
def score(ptr,idx,w,x):
    value=0.
    for i in range(len(x)):
        for e in range(ptr[i],ptr[i+1]):
            j=idx[e]
            if j>i and x[i]!=x[j]:value+=w[e]
    return value

@njit(cache=True,nogil=True)
def arc(ptr,idx,w,a,b):
    """Exact signed flip gains with grouped equal-angle events."""
    n=len(a)
    first=np.empty(n,np.uint8);angles=np.empty(n,np.float64)
    vertices=np.empty(n,np.int32);count=0
    for i in range(n):
        if b[i]==0:
            first[i]=a[i]>0
        else:
            first[i]=b[i]<0
            angles[count]=np.arctan(-a[i]/b[i]);vertices[count]=i;count+=1
    order=np.argsort(angles[:count])
    spins=1.-2.*first.astype(np.float64)
    gains=np.empty(n,np.float64)
    for i in range(n):
        h=0.
        for e in range(ptr[i],ptr[i+1]):h+=w[e]*spins[idx[e]]
        gains[i]=spins[i]*h
    value=score(ptr,idx,w,first);best=value;prefix=0;t=0;distinct=0
    while t<count:
        angle=angles[order[t]];distinct+=1
        while t<count and angles[order[t]]==angle:
            i=vertices[order[t]];g=gains[i];value+=g
            for e in range(ptr[i],ptr[i+1]):
                j=idx[e];gains[j]-=2.*w[e]*spins[i]*spins[j]
            spins[i]=-spins[i];gains[i]=-g;t+=1
        if value>best+1e-8:best=value;prefix=t
    for k in range(prefix):first[vertices[order[k]]]^=1
    lo=angles[order[prefix-1]] if prefix else -np.pi/2
    hi=angles[order[prefix]] if prefix<count else np.pi/2
    return .5*lo+.5*hi,first,best,distinct+1

@njit(cache=True,parallel=True,nogil=True)
def arcs(ptr,idx,w,a,b):
    k=b.shape[0];n=len(a)
    theta=np.empty(k,np.float64);expected=np.empty((k,n),np.uint8)
    predicted=np.empty(k,np.float64);intervals=np.empty(k,np.int64)
    for j in prange(k):
        theta[j],expected[j],predicted[j],intervals[j]=arc(ptr,idx,w,a,b[j])
    return theta,expected,predicted,intervals

@njit(cache=True,parallel=True,nogil=True)
def audit_candidates(ptr,idx,w,expected,predicted,actual,baseline):
    k=len(predicted);values=np.empty(k,np.float64);valid=np.zeros(k,np.bool_)
    for j in prange(k):
        x=actual[j]
        value=score(ptr,idx,w,x)
        same=True
        for i in range(len(x)):
            if x[i]!=expected[j,i]:same=False;break
        ok=same and abs(value-predicted[j])<=1e-6 and value>=baseline-1e-8
        valid[j]=ok;values[j]=value if ok else baseline
    return values,valid

def guard():
    if psutil.virtual_memory().available>=5*GIB:return
    e47.trim_process_working_set()
    if psutil.virtual_memory().available<2*GIB:raise MemoryError("Protected system RAM reserve exhausted")

def batch_width(n,remaining):
    # Account for both projection matrices, sort/gain scratch and labels.
    # Keep 5 GiB for OS/other processes. Never reduce the total proposal count.
    avail=psutil.virtual_memory().available
    return max(1,min(remaining,get_num_threads(),int(max(0,avail-5*GIB)//max(1,112*n))))

def project(y,r,guard_fn=guard):
    # Positive quantization scales cancel in signs/angles. Float64 arithmetic.
    return proj.project_rows(y,r,block_rows=2048,memory_guard=guard_fn)

def sweep_round(a,y,r,x,best,tangents,limit=None,guard_fn=guard):
    """All directions share the frozen incumbent. Choose only after every subbatch."""
    ptr,idx,w=a.indptr,a.indices,a.data
    aa=project(y,r,guard_fn)
    n=len(x);chosen=r.copy();labels=x.copy();winner=float(best)
    scores=[];effort=[];validity=[];widths=[];durations=[]
    off=0
    while off<len(tangents):
        k=min(limit or len(tangents),batch_width(n,len(tangents)-off))
        ts=tangents[off:off+k];t0=time.perf_counter_ns()
        bb=np.ascontiguousarray(project(y,ts.T,guard_fn).T)
        theta,expected,predicted,intervals=arcs(ptr,idx,w,aa,bb)
        del bb
        normals=np.array([unit(np.cos(t)*r+np.sin(t)*v) for t,v in zip(theta,ts)])
        actual=np.ascontiguousarray((project(y,normals.T,guard_fn)>0).T,dtype=np.uint8)
        values,valid=audit_candidates(ptr,idx,w,expected,predicted,actual,best)
        for j,value in enumerate(values):
            if valid[j] and value>winner+1e-8:
                winner=float(value);chosen=normals[j].copy();labels=actual[j].copy()
        scores.extend(values.tolist());effort.extend(intervals.tolist());validity.extend(valid.tolist())
        widths.append(k);durations.append(time.perf_counter_ns()-t0)
        del expected,actual
        off+=k;guard_fn()
    return chosen,labels,winner,np.asarray(scores),np.asarray(effort),np.asarray(validity),widths,durations

def cfg():return e47.read_json(CFG)

def verify(spec):
    home=Path(os.environ["USERPROFILE"])/"maxkcut-archives"
    folder=home/spec["archive"]/spec["name"]
    m=e47.read_json(folder/"factor.json")
    graph=e47.read_json(folder/"graph.json")
    if m["rank"]!=spec["rank"] or spec["rank"]!=e47.recommended_rank(spec["n"]) or m["factor_sha256"]!=spec["factor_sha256"]:raise RuntimeError("Frozen factor identity/rank mismatch")
    if m.get("graph_meta",m.get("graph"))!=graph:raise RuntimeError("Graph receipt mismatch")
    for k in ("name","n","m","matrix","group","source"):
        if graph["spec"][k]!=spec[k]:raise RuntimeError("Graph specification mismatch: "+k)
    for file,sha in (("graph.npz",graph["csr_file_sha256"]),("source.mat",graph["source_sha256"])):
        if e47.sha256_file(folder/file)!=sha:raise RuntimeError("Graph checksum mismatch")
    if spec["storage"]=="float64":
        path=folder/"factor.npy"
        if e47.sha256_file(path)!=spec["factor_sha256"]:raise RuntimeError("Float64 factor hash mismatch")
        y=np.load(path,mmap_mode="r");scales=None
        if y.dtype!=np.float64:raise RuntimeError("Float64 dtype mismatch")
    else:
        paths=[folder/"factor_q16.npy",folder/"factor_scale.npy"]
        if e47.pair_sha256(*paths)!=spec["factor_sha256"]:raise RuntimeError("Quantized factor hash mismatch")
        y,scales=(np.load(p,mmap_mode="r") for p in paths)
        if y.dtype!=np.int16 or scales.dtype!=np.float32 or scales.shape!=(spec["n"],) or not np.all(np.isfinite(scales)) or not np.all(scales>0):raise RuntimeError("Invalid quantized factor")
    if y.shape!=(spec["n"],spec["rank"]):raise RuntimeError("Factor dimensions mismatch")
    a=sparse.load_npz(folder/"graph.npz").tocsr();a.sort_indices()
    if a.shape!=(spec["n"],spec["n"]) or a.nnz!=2*spec["m"] or not np.all(a.data==1):raise RuntimeError("Unexpected graph")
    print("Verified immutable factor",spec["name"],spec["rank"],spec["factor_sha256"],flush=True)
    return a,y,scales

def save(path,arrays):
    path.parent.mkdir(parents=True,exist_ok=True)
    e38.write_npz(path,arrays)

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
                    candidate_cuts=np.asarray(candidates,np.float64).reshape(-1,32),
                    candidate_intervals=np.asarray(candidate_intervals,np.int64).reshape(-1,32),
                    candidate_valid=np.asarray(candidate_valid,np.bool_).reshape(-1,32),
                    subbatch_widths=np.asarray(subbatch_widths,np.int64).reshape(-1,32),
                    subbatch_ns=np.asarray(subbatch_ns,np.int64).reshape(-1,32),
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
    parallel=method=="parallel-sweep32"
    d=settings["batch_directions"] if parallel else 1
    if parallel and d!=32:raise ValueError("HS32 requires 32 directions per batch")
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
        candidates.append(list(cs)+[float("nan")]*(32-len(cs)))
        candidate_intervals.append(list(ci)+[0]*(32-len(ci)))
        candidate_valid.append(list(cv)+[False]*(32-len(cv)))
        subbatch_widths.append(list(sw)+[0]*(32-len(sw)))
        subbatch_ns.append(list(sn)+[0]*(32-len(sn)))
        wall.append(prior_w+time.perf_counter_ns()-w0);cpu.append(prior_c+time.process_time_ns()-c0)
        rounds=len(cut)-1
        if certified is not None and best>=certified:reason="certified_optimum"
        elif stable:reason="stable"
        elif method!="kmeansnm" and eff[-1]-last_record_eff>=patience:reason="patience"
        elif eff[-1]>=settings["min_directions"] and wall[-1]>=settings["min_wall_seconds"]*1e9:reason="joint_horizon"
        elif rounds>=settings["max_rounds"]:reason="round_limit"
        elif test_rounds is not None and rounds>=test_rounds:reason="test_rounds"
        if reason or rounds-saved_round>=settings["checkpoint_rounds"] or wall[-1]-saved_wall>=settings["checkpoint_seconds"]*1e9:
            guard()
            if shutil.disk_usage(path.parent if path.parent.exists() else path.parent.parent).free<5*GIB:raise OSError("Protected disk reserve exhausted")
            save(path,arrays())
            print(key["graph"],key["start"],method,"round",rounds,"effort",eff[-1],"best",best,"seconds",wall[-1]/1e9,"stop",reason,flush=True)
            prior_w=wall[-1];prior_c=cpu[-1];saved_wall=prior_w;saved_round=rounds;w0=time.perf_counter_ns();c0=time.process_time_ns()
    save(path,arrays());return arrays()

def audit(data,a,initial):
    c=data["cut"];b=data["best"];w=data["wall_ns"];cpu=data["cpu_ns"];d=data["directions"];idx=data["record_idx"]
    assert len(c)==len(b)==len(w)==len(cpu)==len(d)
    assert c[0]==initial and w[0]==cpu[0]==d[0]==0
    assert np.all(np.isfinite(c)) and np.all(c>=0) and np.all(c<=a.nnz//2)
    assert np.array_equal(b,np.maximum.accumulate(c)) and all(np.all(np.diff(z)>=0) for z in (w,cpu,d))
    np.testing.assert_array_equal(idx,np.flatnonzero(np.r_[True,np.diff(b)>1e-8]))
    for i,packed in zip(idx,data["record_labels"]):
        assert e43.independent_score(a,np.unpackbits(packed)[:a.shape[0]])==c[i]
    for i,count in enumerate(np.diff(d)):
        vals=data["candidate_cuts"][i,:count];assert np.isfinite(vals).all()
        assert np.isclose(vals.max(),c[i+1])
    assert str(data["reason"])!="incomplete"

def run(name,lo,hi,archive,out):
    settings=cfg();spec=next(g for g in settings["graphs"] if g["name"]==name)
    if platform.node().upper()!=spec["machine"].upper():raise RuntimeError("Wrong physical machine")
    if not 0<=lo<hi<=settings["starts"]:raise ValueError("Invalid shard")
    archive=archive/name;archive.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    a,y,scales=verify(spec)
    threads=min(settings["threads"],config.NUMBA_NUM_THREADS,os.cpu_count() or 1)
    set_num_threads(threads)
    identity={"protocol":settings["protocol"],"factor_sha256":spec["factor_sha256"],"machine":platform.node(),"threads":threads,"python":platform.python_version(),"numpy":np.__version__,"sources":{str(p):e47.sha256_file(p) for p in (CFG,Path(__file__),Path(proj.__file__),Path(e36.__file__))}}
    print("Production",name,"threads",threads,"starts",lo,hi,flush=True)
    # Compile both sparse kernels before timing; no separate benchmark.
    toy=sparse.csr_matrix(np.array([[0.,1.],[1.,0.]]));toy_y=np.eye(2);toy_r=np.array([1.,0.]);toy_x=np.array([1,0],np.uint8)
    sweep_round(toy,toy_y,toy_r,toy_x,1.,np.array([[0.,1.]]),guard_fn=lambda:None)
    rows=[]
    with threadpool_limits(limits=threads):
        for start in range(lo,hi):
            graph_id=[g["name"] for g in settings["graphs"]].index(name)
            seed=[2026,52,graph_id,start]
            normal=unit(np.random.default_rng([*seed,0]).standard_normal(y.shape[1]))
            initial=(project(y,normal)>0).astype(np.uint8)
            initial_cut=score(a.indptr,a.indices,a.data,initial)
            for method in settings["methods"]:
                folder=archive/f"{start:02d}";folder.mkdir(exist_ok=True)
                path=folder/(method+".npz")
                key=dict(identity,graph=name,start=start,method=method)
                data=run_path(a,y,scales,normal,initial,initial_cut,method,[*seed,1],key,path,settings)
                audit(data,a,initial_cut)
                compact=out/f"{name}-{start:02d}-{method}.npz"
                save(compact,{k:data[k] for k in ("cut","best","wall_ns","cpu_ns","directions","intervals","candidate_cuts","candidate_intervals","candidate_valid","subbatch_widths","subbatch_ns","reason")})
                row=dict(graph=name,start=start,method=method,n=spec["n"],m=spec["m"],reference=spec.get("reference"),rank=spec["rank"],factor_sha256=spec["factor_sha256"],initial_cut=float(initial_cut),best_cut=float(data["best"][-1]),rounds=len(data["cut"])-1,directions=int(data["directions"][-1]),intervals=int(data["intervals"][-1]),wall_seconds=float(data["wall_ns"][-1])/1e9,cpu_seconds=float(data["cpu_ns"][-1])/1e9,reason=str(data["reason"]),path=compact.name,sha256=e47.sha256_file(compact),raw_sha256=e47.sha256_file(path))
                rows.append(row)
                e47.write_json(out/"manifest.json",dict(identity=identity,graph=name,start=lo,end=hi,records=rows))
    assert len(rows)==(hi-lo)*len(settings["methods"])

def test():
    import tempfile
    rng=np.random.default_rng(52)
    set_num_threads(min(4,config.NUMBA_NUM_THREADS))
    y=rng.normal(size=(21,7));y/=np.linalg.norm(y,axis=1)[:,None]
    raw=np.triu(rng.integers(-2,4,(21,21)),1);signed=sparse.csr_matrix(raw+raw.T,dtype=float)
    r=unit(rng.normal(size=7));x=(y@r>0).astype(np.uint8)
    best=score(signed.indptr,signed.indices,signed.data,x)
    ts=np.array([tangent(r,z) for z in rng.normal(size=(32,7))])
    for vectors in (y,np.rint(y*30000).astype(np.int16)):
        x=(vectors@r>0).astype(np.uint8);best=score(signed.indptr,signed.indices,signed.data,x)
        rr,xx,v,cs,ci,cv,sw,sn=sweep_round(signed,vectors,r,x,best,ts,guard_fn=lambda:None)
        refs=[proj.optimize_prepared_factor(prepare(signed),vectors,r,t)[2]["realized_arc_cut"] for t in ts]
        np.testing.assert_allclose(cs,refs,atol=1e-8)
        assert v==max(best,max(refs)) and v==score(signed.indptr,signed.indices,signed.data,xx)
        np.testing.assert_array_equal(project(vectors,rr,lambda:None)>0,xx)
        two=sweep_round(signed,vectors,r,x,best,ts,limit=2,guard_fn=lambda:None)
        np.testing.assert_array_equal(two[3],cs)
    a=sparse.csr_matrix((raw>0)+(raw.T>0),dtype=float)
    a.data[:]=1.
    x=(y@r>0).astype(np.uint8);best=score(a.indptr,a.indices,a.data,x)
    settings=cfg();assert settings["starts"]==1
    settings.update(patience_directions=10000,patience_parallel_batches=10000,min_directions=10000,max_rounds=10000)
    with tempfile.TemporaryDirectory() as temp:
        for method in settings["methods"]:
            path=Path(temp)/(method+".npz")
            key={"graph":"test","start":0,"method":method}
            z=run_path(a,y,None,r,x,best,method,[52,1],key,path,settings,test_rounds=3)
            audit(z,a,best)
            z2=run_path(a,y,None,r,x,best,method,[52,1],key,path,settings,test_rounds=3)
            np.testing.assert_array_equal(z["best"],z2["best"])
    # A triangle has maximum cut 2 < the trivial edge bound 3. Starting
    # at that cut prevents strict improvement without triggering certification.
    triangle=sparse.csr_matrix(np.ones((3,3))-np.eye(3))
    ty=np.array([[1.,0.],[-1.,0.],[0.,1.]])
    tr=unit(np.array([1.,1.]));tx=(ty@tr>0).astype(np.uint8)
    tb=score(triangle.indptr,triangle.indices,triangle.data,tx)
    assert tb==2 and triangle.nnz//2==3
    patience_settings=cfg()
    assert patience_settings["patience_directions"]==10
    assert patience_settings["patience_parallel_batches"]==10
    assert patience_settings["batch_directions"]==32
    with tempfile.TemporaryDirectory() as temp:
        for method in ("gw","random-sweep","centroid-sweep","parallel-sweep32"):
            path=Path(temp)/(method+".npz")
            key={"graph":"patience-test","start":0,"method":method}
            z=run_path(triangle,ty,None,tr,tx,tb,method,[52,10],key,path,patience_settings)
            audit(z,triangle,tb)
            expected=320 if method=="parallel-sweep32" else 10
            assert str(z["reason"])=="patience"
            assert int(z["directions"][-1])==expected
            assert len(z["cut"])-1==10
            np.testing.assert_array_equal(z["best"],np.full(len(z["best"]),tb))
    print("PASS: serial patience 10 proposals; HS32 patience 10 batches / 320 proposals",flush=True)
    print("PASS exact 32-arc signed/quantized equivalence, bounded subbatches, five methods, checkpoint replay",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("command",choices=["test","round"])
    p.add_argument("--graph");p.add_argument("--lo",type=int);p.add_argument("--hi",type=int)
    p.add_argument("--archive",type=Path);p.add_argument("--output",type=Path)
    x=p.parse_args()
    if x.command=="test":test()
    else:run(x.graph,x.lo,x.hi,x.archive,x.output)
