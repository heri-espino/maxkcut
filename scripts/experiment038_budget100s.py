"""Experiment038: 100-second, 48-start additive extension; no SDP solves."""
from __future__ import annotations
import argparse,csv,json,os,platform,shutil,time
from array import array
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import numpy as np
from threadpoolctl import threadpool_limits
import experiment033_raw_hyperplane_sweep as e33
import experiment036_inertia_guided as e36
import experiment037_best_known as e37
import experiment038_patience300 as e38
from experiment038_prepared_sweep import prepare,optimize_prepared
from experiment038_fair_replay import replay as fixed_replay
from experiment038_export_trajectories import text_sha

METHODS=("gw","random-sweep","kmeansnm","centroid-sweep")
STARTS=48
SHARDS=6
BUDGET_NS=100_000_000_000
WORKERS=24
PROTOCOL="budget100s-48-v1"

def read(p):
    return json.loads(Path(p).read_text(encoding="utf8"))

def initial(g,s,y,edges):
    rng=e37.rng_for(g,s)
    r=-e33.unit(rng.standard_normal((2,y.shape[1]))[0])
    x=(y@r>0).astype(np.uint8)
    return r,x,e33.score(edges,x),rng

def proposals(g,s):
    return np.random.default_rng(np.random.SeedSequence([e37.SEED,37,int(g[1:]),s,1]))

def eligible_count(wall,budget):
    return int(np.searchsorted(wall,budget,side="right"))

def trace(graph,y,r,x,c,km_rng,rng,k,prepared,certified=None,budget_ns=BUDGET_NS,test_steps=None):
    """Wall deadline after shared initial cut; no patience or attempt cap.
    Archive a crossing attempt but never credit its cut at the deadline.
    """
    edges=prepared[1];r=r.copy();x=x.copy();previous=x.copy();best=float(c);failed=True
    cuts=array("d",[c]);wall=array("q",[0]);cpu=array("q",[0]);intervals=array("q",[1])
    record_idx=[0];record_labels=[np.packbits(x)]
    if certified is not None:
        assert c<=certified+1e-7
    if certified is not None and c>=certified-1e-8:
        reason="certified_optimum";actual_wall=actual_cpu=0
    else:
        w0=time.perf_counter_ns();p0=time.process_time_ns()
        reason="budget"
        while time.perf_counter_ns()-w0<budget_ns:
            stable=False
            if k!=2:z=rng.standard_normal(y.shape[1])
            if k==0:
                rr=e33.unit(z);xx=(y@rr>0).astype(np.uint8)
                v=e33.score(edges,xx);iv=1
            elif k in (1,3):
                if k==3:
                    q=None
                    if not failed:q=e36.direction(y[x==1].sum(axis=0),y[x==0].sum(axis=0),"centroid")
                    u,_=e36.tangent(r,q,z)
                else:
                    u=z-(z@r)*r
                    if np.linalg.norm(u)<=1e-13:
                        u=np.eye(len(r))[np.argmin(np.abs(r))];u-=(u@r)*r
                    u=e33.unit(u)
                rr,xx,info=optimize_prepared(prepared,y,r,u);xx=xx.astype(np.uint8)
                v=e33.score(edges,xx);iv=info["distinct_events"]+1
                assert abs(v-info["realized_arc_cut"])<=1e-7 and v>=best-1e-7
                hit=v>best+e38.EPS
                if hit:r,x=rr.copy(),xx.copy()
                failed=not hit
            else:
                centers=e38.update_centers(y,previous,km_rng)
                xx=np.argmax(y@centers.T,axis=1).astype(np.uint8);v=e33.score(edges,xx);iv=1
                stable=np.array_equal(xx,previous)
                if not stable:previous=xx.copy()
            if v>best+e38.EPS:
                best=v;record_idx.append(len(cuts));record_labels.append(np.packbits(xx))
            cuts.append(v);intervals.append(iv)
            pc=time.process_time_ns()-p0;wc=time.perf_counter_ns()-w0
            cpu.append(pc);wall.append(wc)
            if certified is not None:assert best<=certified+1e-7
            if wc>budget_ns:break
            if certified is not None and best>=certified-1e-8:
                reason="certified_optimum";break
            if stable:reason="stable";break
            if test_steps is not None and len(cuts)-1>=test_steps:
                reason="test_steps";break
        actual_cpu=time.process_time_ns()-p0;actual_wall=time.perf_counter_ns()-w0
    return dict(cut=np.asarray(cuts),wall_ns=np.asarray(wall),cpu_ns=np.asarray(cpu),intervals=np.asarray(intervals),record_idx=np.asarray(record_idx,dtype=np.int64),record_labels=np.asarray(record_labels,dtype=np.uint8),actual_wall_ns=np.int64(actual_wall),actual_cpu_ns=np.int64(actual_cpu),reason=np.asarray(reason))

def audit(d,raw,n,ref,c,budget=BUDGET_NS):
    cut=d["cut"];w=d["wall_ns"];p=d["cpu_ns"];iv=d["intervals"]
    assert len(cut)==len(w)==len(p)==len(iv) and len(cut)>=1
    assert cut[0]==c and w[0]==p[0]==0 and np.isfinite(cut).all()
    assert (np.diff(w)>=0).all() and (np.diff(p)>=0).all() and (iv>=1).all()
    assert d["actual_wall_ns"]>=w[-1] and d["actual_cpu_ns"]>=p[-1]
    rid=d["record_idx"];assert rid[0]==0
    expected=np.flatnonzero(np.r_[True,np.diff(np.maximum.accumulate(cut))>e38.EPS])
    np.testing.assert_array_equal(rid,expected)
    assert len(rid)==len(d["record_labels"])
    ii,jj=raw[:,:2].astype(int).T-1;weights=raw[:,2]
    for idx,packed in zip(rid,d["record_labels"]):
        labels=np.unpackbits(packed)[:n]
        assert abs(float(weights[labels[ii]!=labels[jj]].sum())-cut[idx])<=1e-7
    if ref["certified"]:assert cut.max()<=ref["reference"]+1e-7
    ne=eligible_count(w,budget);assert ne>=1 and len(w)-ne<=1
    reason=str(d["reason"])
    if reason=="budget":assert int(d["actual_wall_ns"])>=budget
    if reason=="certified_optimum":assert ref["certified"] and cut[:ne].max()>=ref["reference"]-1e-8
    return ne

def compact(d,ne):
    idx=np.unique(np.r_[0,min(1,ne-1),d["record_idx"][d["record_idx"]<ne],ne-1])
    c=np.maximum.accumulate(d["cut"][:ne])
    return dict(cut=c[idx],wall_ns=d["wall_ns"][idx],cpu_ns=d["cpu_ns"][idx],attempt=idx,
        eligible_attempts=ne-1,raw_attempts=len(d["cut"])-1,intervals=int(d["intervals"][1:ne].sum()),
        first_wall_ns=int(d["wall_ns"][1]) if len(d["wall_ns"])>1 else -1,
        first_cpu_ns=int(d["cpu_ns"][1]) if len(d["cpu_ns"])>1 else -1,
        actual_wall_ns=int(d["actual_wall_ns"]),actual_cpu_ns=int(d["actual_cpu_ns"]),
        last_eligible_wall_ns=int(d["wall_ns"][ne-1]),last_eligible_cpu_ns=int(d["cpu_ns"][ne-1]),
        zero_cpu_increments=int((np.diff(d["cpu_ns"][:ne])==0).sum()),
        zero_wall_increments=int((np.diff(d["wall_ns"][:ne])==0).sum()),reason=str(d["reason"]))

def job(args):
    g,shard,archive,out,ident,prior=args
    with threadpool_limits(limits=1):
        graph,y,rec=e33.inputs(g);ref=e37.references()[g];prepared=prepare(graph)
        raw=np.loadtxt(Path(rec["graph_path"].replace("\\","/")),skiprows=1,ndmin=2)
        cert=ref["reference"] if ref["certified"] else None
        e33.warmup()
        for k in range(4):
            r,x,c,_=initial(g,0,y,prepared[1])
            fixed_replay(graph,y,r,x,c,None,e37.rng_for(g,0),k,1,prepared,proposals(g,0))
        dest=archive/"graphs"/g;dest.mkdir(parents=True,exist_ok=True)
        rows=[]
        for s in range(shard*8,shard*8+8):
            r,x,c,_=initial(g,s,y,prepared[1])
            if s<30:np.testing.assert_allclose(100*c/ref["reference"],prior[s+1],rtol=0,atol=1e-8)
            for k0 in np.roll(np.arange(4),-((s+int(g[1:]))%4)):
                k=int(k0);f=dest/f"start-{s:02d}-{k}.npz";m=f.with_suffix(".json")
                identity=dict(ident,graph=g,start=s,method=METHODS[k],graph_sha=rec["graph_sha256"],factor_sha=rec["factor_sha256"],reference=ref)
                if m.exists():
                    saved=read(m);assert saved["identity"]==identity and saved["sha256"]==e38.digest(f)
                    with np.load(f,allow_pickle=False) as z:d={key:z[key] for key in z.files}
                    ne=audit(d,raw,len(y),ref,c)
                else:
                    if shutil.disk_usage(archive).free<10*2**30:raise RuntimeError("Less than 10 GiB free on archive; stopping safely")
                    _,_,_,kr=initial(g,s,y,prepared[1])
                    d=trace(graph,y,r,x,c,kr,proposals(g,s),k,prepared,cert)
                    ne=audit(d,raw,len(y),ref,c)
                    e38.write_npz(f,d);e38.write_json(m,dict(identity=identity,sha256=e38.digest(f)))
                z=compact(d,ne)
                p=out/"events"/g/f"start-{s:02d}-{k}.npz";p.parent.mkdir(parents=True,exist_ok=True)
                e38.write_npz(p,{key:z[key] for key in ("cut","wall_ns","cpu_ns","attempt")})
                row={key:v for key,v in z.items() if key not in ("cut","wall_ns","cpu_ns","attempt")}
                row.update(graph=g,start=s+1,method=METHODS[k],reference=ref["reference"],certified=ref["certified"],initial_cut=c,best_cut=float(z["cut"][-1]),path=p.relative_to(out).as_posix(),sha256=e38.digest(p),raw_path=f.relative_to(archive).as_posix(),raw_sha256=e38.digest(f),raw_manifest_sha256=e38.digest(m))
                rows.append(row)
                print(g,s+1,METHODS[k],row["reason"],row["eligible_attempts"],flush=True)
                del d,z
        assert len(rows)==32
        return rows

def main(data,archive,out,shard,workers):
    data,archive,out=map(Path,(data,archive,out))
    assert 0<=shard<SHARDS and workers==WORKERS and (os.cpu_count() or 0)>=WORKERS
    assert archive.resolve()!=out.resolve() and archive.resolve() not in out.resolve().parents
    archive.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    assert shutil.disk_usage(archive).free>=10*2**30
    with (data/"per_start_policy.csv").open(newline="",encoding="utf8") as f:
        old=list(csv.DictReader(f))
    prior={}
    for a in old:
        if a["method"]=="gw" and int(a["patience"])==300:prior.setdefault(a["graph"],{})[int(a["start"])]=float(a["initial"])
    assert set(prior)==set(e33.GRAPHS) and all(len(v)==30 for v in prior.values())
    sources=[__file__,e33.__file__,e36.__file__,e37.__file__,e38.__file__,"scripts/experiment038_prepared_sweep.py","scripts/experiment038_fair_replay.py","src/maxkcut/eva_direct_rounding.py","src/maxkcut/objective.py"]
    ident=dict(experiment="038",protocol=PROTOCOL,budget_ns=BUDGET_NS,starts=STARTS,workers=workers,machine=platform.node(),python=platform.python_version(),numpy=np.__version__,sources={Path(p).name:e33.source_sha(p) for p in sources},inventory_sha=text_sha(e33.INVENTORY),reference_sha=text_sha(e37.REFERENCE),clock_info={k:vars(time.get_clock_info(k)) for k in ("perf_counter","process_time")})
    print("Protocol",ident,"shard",shard,"archive",archive,flush=True)
    tasks=[(g,shard,archive,out,ident,prior[g]) for g in e33.GRAPHS]
    rows=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for future in as_completed([pool.submit(job,t) for t in tasks]):rows.extend(future.result())
    rows.sort(key=lambda a:(int(a["graph"][1:]),a["start"],METHODS.index(a["method"])))
    assert len(rows)==71*8*4 and len({(a["graph"],a["start"],a["method"]) for a in rows})==len(rows)
    e38.write_json(out/"manifest.json",dict(identity=ident,shard=shard,archive_root=str(archive.resolve()),records=rows,new_eva_solves=0))
    print("Complete shard",shard,len(rows),"verified paths",flush=True)

def test():
    from scipy import sparse
    rng=np.random.default_rng(3848);y=rng.normal(size=(21,5));y/=np.linalg.norm(y,axis=1)[:,None]
    a=np.triu(rng.integers(-3,6,size=(21,21)),1);graph=sparse.csr_matrix(a+a.T,dtype=float)
    i,j=np.triu_indices(len(y),1);raw=np.column_stack((i+1,j+1,a[i,j]));p=prepare(graph);e33.warmup()
    for k in range(4):
        r,x,c,kr=initial("G1",2,y,p[1])
        d=trace(graph,y,r,x,c,kr,proposals("G1",2),k,p,budget_ns=10**10,test_steps=20)
        old=fixed_replay(graph,y,r,x,c,None,e37.rng_for("G1",2),k,len(d["cut"])-1,p,proposals("G1",2))
        np.testing.assert_allclose(d["cut"],old["cut"],rtol=0,atol=1e-7)
        np.testing.assert_array_equal(d["intervals"],old["intervals"])
        np.testing.assert_array_equal(d["record_labels"],old["labels"][d["record_idx"]])
        ne=audit(d,raw,len(y),{"certified":False},c,10**10)
        assert compact(d,ne)["cut"][-1]==d["cut"].max()
    assert eligible_count(np.array([0,99,100,101]),100)==3
    r,x,c,kr=initial("G1",2,y,p[1]);d=trace(graph,y,r,x,c,kr,proposals("G1",2),0,p,certified=c)
    assert len(d["cut"])==1 and str(d["reason"])=="certified_optimum"
    d=trace(graph,y,r,x,c,kr,proposals("G1",2),0,p,budget_ns=1)
    ne=audit(d,raw,len(y),{"certified":False},c,1);assert ne==1
    print("PASS four fixed path prefixes, independent record audits, deadline and certified stop",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true")
    for k in ("data","archive","output"):p.add_argument("--"+k)
    p.add_argument("--shard",type=int);p.add_argument("--workers",type=int,default=WORKERS)
    a=p.parse_args()
    if a.test:test()
    else:main(a.data,a.archive,a.output,a.shard,a.workers)
