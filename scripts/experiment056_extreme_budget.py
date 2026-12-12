"""E056: independent long-budget rounding on frozen E038 factors, no patience."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, platform, time
from pathlib import Path
import numpy as np
import scipy
import numba
from numba import njit, prange
from threadpoolctl import threadpool_limits
import experiment038_hs96 as old
from maxkcut.eva import load_eva_factor
from maxkcut.io import load_graph

SOURCE=Path("results/gset/experiment038-patience300/full/refined/parallel-hs96-fresh-eva/run-48917387138-1")
SOURCE_SHA="082aa6f7c0db6e09329ff7c4197918b9d9532ef3"
METHODS=("gw","kmeansnm","random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96")
WIDTH={"parallel-sweep32":32,"parallel-sweep96":96}
TARGETS=("random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96")
STAGES={
 "calibration": (("G1","G22","G81"),3,100_000,30),
 "full100k": (tuple(old.GRAPHS),30,100_000,120),
 "full1m": (tuple(old.GRAPHS),30,1_000_000,180),
 "extreme": (("G1","G11","G22","G32","G43","G48","G55","G60","G67","G81"),3,100_000_000,1800),
}
EPS=1e-8
COLS=("rounds","directions","intervals","seconds","cpu_seconds","best")
RECCOLS=("rounds","directions","intervals","seconds","cpu_seconds","cut")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding="utf8"))
def dump(p,v):
    p=Path(p);tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n",encoding="utf8");os.replace(tmp,p)
def csvout(p,rows):
    with Path(p).open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def readcsv(p):
    with Path(p).open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def checktext(p,expected):
    raw=Path(p).read_bytes();lf=raw.replace(b"\r\n",b"\n")
    assert expected in {hashlib.sha256(x).hexdigest() for x in (raw,lf,lf.replace(b"\n",b"\r\n"))}
def proposal_rng(g,s):
    # Independent of the historical target-generation stream.
    return np.random.default_rng(np.random.SeedSequence([2026,56,int(g[1:]),s,1]))

@njit(cache=True,nogil=True,parallel=True)
def scores(i,j,w,labels):
    out=np.empty(labels.shape[0],np.float64)
    for k in prange(labels.shape[0]):
        v=0.
        for e in range(len(w)):
            if labels[k,i[e]]!=labels[k,j[e]]:v+=w[e]
        out[k]=v
    return out

def gw_block(y,edges,r):
    x=np.ascontiguousarray((y@r.T>0).T,dtype=np.uint8)
    return scores(*edges,x),x

def independent_score(raw,x):
    i,j=raw[:,:2].astype(np.int64).T-1
    return float(raw[x[i]!=x[j],2].sum())

def input_graph(g):
    folder=SOURCE/"graphs"/g;m=read(folder/"manifest.json");ident=m["identity"]
    assert m["complete"] and m["completed_starts"]==30 and ident["graph"]==g
    assert sha(folder/"eva.npz")==ident["factor_sha256"]
    checktext(folder/"per_start_policy.csv",m["policy_sha256"])
    graph_path=Path("data")/(g+".txt");checktext(graph_path,ident["graph_sha256"])
    graph=load_graph(graph_path);raw=np.loadtxt(graph_path,skiprows=1,ndmin=2)
    y,state=load_eva_factor(folder/"eva.npz");y=np.ascontiguousarray(y,dtype=np.float64)
    assert y.shape==(graph.shape[0],ident["rank"])
    prep=old.prepare(graph)
    edges=tuple(np.ascontiguousarray(a) for a in prep[1])
    prior=[r for r in readcsv(folder/"per_start_policy.csv") if int(r["patience"])==300]
    lookup={(r["method"],int(r["start"])-1):r for r in prior}
    assert len(lookup)==180
    return y,raw,prep,edges,lookup,ident

def calibrate(y,edges,folder,identity,blas_threads):
    path=folder/"calibration.json"
    if path.exists():
        z=read(path);assert z["identity"]==identity
        return z
    rng=np.random.default_rng(56001);r=rng.standard_normal((4096,y.shape[1]))
    rows=[];expected=None
    with threadpool_limits(limits=blas_threads,user_api="blas"):
        gw_block(y,edges,r[:64])
        for b in (64,256,1024):
            for trial in range(2):
                t=time.perf_counter()
                vals=np.concatenate([gw_block(y,edges,r[k:k+b])[0] for k in range(0,len(r),b)])
                sec=time.perf_counter()-t
                if expected is None:expected=vals.copy()
                else:np.testing.assert_allclose(vals,expected,rtol=0,atol=EPS)
                rows.append(dict(batch=b,trial=trial+1,directions=len(r),seconds=sec,per_second=len(r)/sec))
    chosen=max((64,256,1024),key=lambda b:np.median([z["per_second"] for z in rows if z["batch"]==b]))
    z=dict(identity=identity,batch=chosen,trials=rows,calibration_seed=56001,
           note="Calibration uses identical separate draws, not benchmark samples.")
    dump(path,z);print("calibration",identity["graph"],chosen,rows,flush=True)
    return z

def save_checkpoint(path,identity,st,rng,init,r,x,centers,events,records,normals,labels):
    meta=dict(identity=identity,state=st,rng=rng.bit_generator.state,init_rng=init.bit_generator.state)
    tmp=path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp,meta=json.dumps(meta,allow_nan=False),r=r,x=x,centers=centers,
         events=np.asarray(events,dtype=np.float64),records=np.asarray(records,dtype=np.float64),
         normals=np.asarray(normals,dtype=np.float64),labels=np.asarray(labels,dtype=np.uint8))
    os.replace(tmp,path)

def run_path(y,raw,prep,edges,prior,g,s,method,limit,seconds,gw_batch,blas_threads,identity,path):
    init=old.e37.rng_for(g,s)
    centers=init.standard_normal((2,y.shape[1]));centers[1]=-centers[0]
    centers/=np.linalg.norm(centers,axis=1)[:,None]
    r=centers[1].copy();x=(y@r>0).astype(np.uint8)
    initial=independent_score(raw,x)
    assert all(initial==float(prior[m,s]["initial"]) for m in METHODS)
    rng=proposal_rng(g,s)
    st=dict(rounds=0,directions=0,intervals=0,seconds=0.,cpu_seconds=0.,best=initial,failed=True,stop=None)
    events=[[0,0,0,0,0,initial]];records=[[0,0,0,0,0,initial]]
    normals=[r.copy()];labels=[np.packbits(x)]
    if path.exists():
        with np.load(path,allow_pickle=False) as z:
            meta=json.loads(str(z["meta"].item()));assert meta["identity"]==identity
            st=meta["state"];rng.bit_generator.state=meta["rng"];init.bit_generator.state=meta["init_rng"]
            r=z["r"].copy();x=z["x"].copy();centers=z["centers"].copy()
            events=z["events"].tolist();records=z["records"].tolist()
            normals=list(z["normals"]);labels=list(z["labels"])
        assert records[-1][-1]==st["best"] and events[-1][-1]==st["best"]
        assert independent_score(raw,np.unpackbits(labels[-1])[:len(y)])==st["best"]
    if st["stop"] is not None:return st,events,records,normals,labels
    # Warm the selected implementation without consuming the measured stream.
    warm=np.random.default_rng(56002)
    with threadpool_limits(limits=blas_threads if method=="gw" else 1,user_api="blas"):
        if method=="gw":gw_block(y,edges,warm.standard_normal((min(gw_batch,64),y.shape[1])))
        elif method in WIDTH:old.batch(prep,y,r,x,st["best"],warm,WIDTH[method])
        elif method in ("random-sweep","centroid-sweep"):
            old.optimize_prepared(prep,y,r,old.tangent(r,warm.normal(size=y.shape[1])))
        last_save=st["seconds"]
        while st["stop"] is None:
            nd=st["directions"];b=st["best"];stable=False
            if st["seconds"]>=seconds:st["stop"]="elapsed_cap";break
            if method!="kmeansnm" and nd+(WIDTH.get(method,1))>limit:
                st["stop"]="direction_cap";break
            if method=="kmeansnm" and st["rounds"]>=10000:st["stop"]="lloyd_safety_cap";break
            clock=time.perf_counter();cpu=time.process_time();new=[]
            if method=="gw":
                # Split at exact decade checkpoints, so measured batch end is available there.
                nxt=next((10**k for k in range(9) if 10**k>nd),limit)
                size=min(gw_batch,limit-nd,nxt-nd if nxt>nd else limit-nd)
                z=rng.standard_normal((size,y.shape[1]))
                vv,xx=gw_block(y,edges,z)
                incumbent=b
                for j in np.flatnonzero(vv>np.r_[b,np.maximum.accumulate(np.r_[b,vv])[1:-1]]+EPS):
                    if vv[j]>incumbent+EPS:
                        # Verify the returned label and score on the original edge list.
                        assert independent_score(raw,xx[j])==vv[j]
                        proj=y@z[j]
                        assert not np.any(np.abs(proj[(proj>0)!=xx[j]])>1e-10)
                        incumbent=float(vv[j]);new.append((nd+int(j)+1,st["intervals"]+int(j)+1,incumbent,z[j].copy(),xx[j].copy()))
                assert incumbent==max(b,float(vv.max()))
                add=size;iv=size;c=incumbent
            elif method=="kmeansnm":
                centers=old.e38.update_centers(y,x,init)
                xx=np.argmax(y@centers.T,axis=1).astype(np.uint8)
                stable=np.array_equal(x,xx);x=xx.copy()
                c=independent_score(raw,xx);rr=centers[1]-centers[0]
                add=0;iv=1
                if c>b+EPS:new.append((0,st["intervals"]+iv,c,rr.copy(),xx.copy()))
            elif method in WIDTH:
                add=WIDTH[method]
                rr,xx,c,vals,ivs,valid=old.batch(prep,y,r,x,b,rng,add);iv=int(ivs.sum())
                assert c>=b-EPS and abs(c-max(b,float(vals.max())))<=EPS
                if c>b+EPS:
                    assert independent_score(raw,xx)==c
                    r=rr.copy();x=xx.copy();new.append((nd+add,st["intervals"]+iv,c,r.copy(),x.copy()))
            else:
                z=rng.standard_normal(y.shape[1])
                if method=="centroid-sweep":
                    q=None
                    if not st["failed"]:
                        _,a,h=old.e36.geometry(y,x);q=old.e36.direction(a,h,"centroid")
                    v,_=old.e36.tangent(r,q,z)
                else:v=old.tangent(r,z)
                rr,xx,info=old.optimize_prepared(prep,y,r,v);c=float(info["realized_arc_cut"]);add=1;iv=info["distinct_events"]+1
                assert c>=b-EPS
                if c>b+EPS:
                    assert independent_score(raw,xx)==c
                    r=rr.copy();x=xx.copy();new.append((nd+1,st["intervals"]+iv,c,r.copy(),x.copy()))
            st["seconds"]+=time.perf_counter()-clock;st["cpu_seconds"]+=time.process_time()-cpu
            st["rounds"]+=1;st["directions"]+=add;st["intervals"]+=iv
            st["best"]=max(b,float(c));st["failed"]=not bool(new)
            for dn,ivn,val,rr,xx in new:
                records.append([st["rounds"],dn,ivn,st["seconds"],st["cpu_seconds"],val])
                normals.append(rr.copy());labels.append(np.packbits(xx))
            events.append([st[k] for k in COLS])
            if stable:st["stop"]="stable"
            if st["seconds"]-last_save>=30 or st["stop"]:
                save_checkpoint(path,identity,st,rng,init,r,x,centers,events,records,normals,labels)
                last_save=st["seconds"];print(g,s+1,method,st,flush=True)
        save_checkpoint(path,identity,st,rng,init,r,x,centers,events,records,normals,labels)
    return st,events,records,normals,labels

def run(g,stage,out,archive):
    graphs,starts,limit,seconds=STAGES[stage];assert g in graphs
    y,raw,prep,edges,prior,ident=input_graph(g)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    folder=Path(archive)/stage/g;folder.mkdir(parents=True,exist_ok=True)
    threads=numba.get_num_threads();blas=min(8,threads)
    common=dict(graph=g,stage=stage,factor_sha256=ident["factor_sha256"],graph_sha256=ident["graph_sha256"],
                source_commit=SOURCE_SHA,script_sha256=sha(__file__),machine=platform.node(),threads=threads,
                blas_threads_gw=blas,numpy=np.__version__,numba=numba.__version__,scipy=scipy.__version__,
                starts=starts,direction_cap=limit,elapsed_cap_s=seconds)
    cal=calibrate(y,edges,folder,common,blas);dump(out/"calibration.json",cal)
    summary=[];targets=[];paths={}
    for s in range(starts):
        for method in METHODS:
            identity=dict(common,start=s+1,method=method,gw_batch=cal["batch"])
            path=folder/f"{s+1:02d}-{method}.npz"
            st,ev,rec,normals,labels=run_path(y,raw,prep,edges,prior,g,s,method,limit,seconds,cal["batch"],blas,identity,path)
            a=np.asarray(ev);b=np.asarray(rec);rr=prior[method,s];ref=float(rr["reference"])
            assert np.all(np.diff(a[:,:5],axis=0)>=-EPS) and np.all(np.diff(a[:,-1])>=-EPS)
            assert np.all(np.diff(b[:,-1])>0) and b[-1,-1]==a[-1,-1]
            assert st["stop"] is not None
            for witness,value in zip(labels,b[:,-1]):
                assert independent_score(raw,np.unpackbits(witness)[:len(y)])==value
            key=f"{s+1:02d}_{method}"
            paths[key+"_events"]=a;paths[key+"_records"]=b
            paths[key+"_normals"]=np.asarray(normals);paths[key+"_labels"]=np.asarray(labels)
            summary.append(dict(graph=g,start=s+1,method=method,reference=ref,initial=float(a[0,-1]),
              best=float(a[-1,-1]),quality=100*a[-1,-1]/ref,rounds=st["rounds"],directions=st["directions"],
              intervals=st["intervals"],seconds=st["seconds"],cpu_seconds=st["cpu_seconds"],
              time_to_best_s=float(b[-1,3]),stop=st["stop"],direction_cap=limit,elapsed_cap_s=seconds,
              checkpoint_sha256=sha(path),historical_cut=float(rr["cut"])))
            if method=="gw":
                for target in TARGETS:
                    for kind,c in (("paired",float(prior[target,s]["cut"])),("best-of-30",max(float(prior[target,j]["cut"]) for j in range(30)))):
                        hits=np.flatnonzero(b[:,-1]>=c-EPS);hit=len(hits)>0
                        h=b[hits[0]] if hit else None
                        targets.append(dict(graph=g,start=s+1,target_method=target,target_kind=kind,target_cut=c,
                            hit=hit,first_direction=int(h[1]) if hit else "",first_observed_seconds=float(h[3]) if hit else "",
                            censor_directions=st["directions"],censor_seconds=st["seconds"],stop=st["stop"]))
            print("complete",g,s+1,method,st,flush=True)
        csvout(out/"per_start.csv",summary);csvout(out/"gw_targets.csv",targets)
        tmp=out/"trajectories.tmp.npz";np.savez_compressed(tmp,**paths);os.replace(tmp,out/"trajectories.npz")
        dump(out/"manifest.json",dict(identity=common,complete=s+1==starts,completed_starts=s+1,
            columns=COLS,record_columns=RECCOLS,archive_root=str(folder.resolve()),
            paths_sha256=sha(out/"trajectories.npz"),summary_sha256=sha(out/"per_start.csv"),targets_sha256=sha(out/"gw_targets.csv")))
    assert len(summary)==starts*6 and len(targets)==starts*8

def test():
    from scipy import sparse
    rng=np.random.default_rng(56);y=rng.normal(size=(21,5));y/=np.linalg.norm(y,axis=1)[:,None]
    a=np.triu(rng.integers(-4,6,(21,21)),1);g=sparse.csr_matrix(a+a.T,dtype=float)
    i,j=np.triu_indices(len(y),1);raw=np.column_stack((i+1,j+1,a[i,j]))
    p=old.prepare(g);e=p[1];z=rng.normal(size=(257,5))
    v,x=gw_block(y,e,z)
    np.testing.assert_array_equal(v,[independent_score(raw,q) for q in x])
    np.testing.assert_array_equal(v,np.concatenate([gw_block(y,e,z[k:k+16])[0] for k in range(0,len(z),16)]))
    n=numba.get_num_threads()
    try:
        numba.set_num_threads(1);u=gw_block(y,e,z)[0]
        numba.set_num_threads(n);np.testing.assert_array_equal(u,v)
    finally:numba.set_num_threads(n)
    # Verify exact record-index extraction within a batch, including ties.
    vv=np.array([3.,2.,4.,4.,5.]);b=2.
    np.testing.assert_array_equal(np.flatnonzero(vv>np.r_[b,np.maximum.accumulate(np.r_[b,vv])[1:-1]]+EPS),[0,2,4])
    old.old_kernel_test()
    print("PASS signed batched GW, scalar equivalence, batch/thread invariance, exact GW record indices and sweep kernel",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--stage",choices=STAGES,default="calibration")
    p.add_argument("--graph");p.add_argument("--out");p.add_argument("--archive");a=p.parse_args()
    if a.test:test()
    else:run(a.graph,a.stage,a.out,a.archive)
