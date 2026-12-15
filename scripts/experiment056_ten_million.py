"""E056 10M: fixed directions, no algorithmic time cap; reuse original audit and kernels."""
from __future__ import annotations
import argparse,json,os,platform,time,subprocess
from pathlib import Path
import numpy as np
import scipy,numba
from threadpoolctl import threadpool_limits
from experiment056_extreme_budget import (
 old,SOURCE_SHA,METHODS,WIDTH,TARGETS,EPS,COLS,RECCOLS,sha,read,dump,csvout,
 proposal_rng,gw_block,scores,independent_score,input_graph,save_checkpoint,test as original_test)
LIMIT=10_000_000
SUBSET=("G1","G11","G22","G32","G43","G48","G55","G60","G67","G81")
MODES=("gw","parallel-sweep32","parallel-sweep96")
def hardware():
    try:
        p=subprocess.run(["nvidia-smi","--query-gpu=name,memory.total,driver_version","--format=csv,noheader"],capture_output=True,text=True,timeout=15)
        gpu=p.stdout.strip() if p.returncode==0 else p.stderr.strip()
    except Exception as e:gpu=repr(e)
    return dict(machine=platform.node(),logical_processors=os.cpu_count(),numba_threads=numba.get_num_threads(),nvidia_smi=gpu)

class GPU:
    """FP64 CUDA matrix multiplication. CPU Numba signed score; uncertain signs re-evaluated."""
    def __init__(self,y,edges,kind):
        self.y=y;self.edges=edges;self.kind=kind
        if kind=="cupy":
            import cupy as cp
            self.lib=cp;self.dy=cp.asarray(y);self.device=str(cp.cuda.runtime.getDeviceProperties(cp.cuda.Device().id)["name"])
        else:
            import torch
            if not torch.cuda.is_available():raise RuntimeError("CUDA unavailable")
            self.lib=torch;self.dy=torch.from_numpy(y).to("cuda",dtype=torch.float64);self.device=torch.cuda.get_device_name()
        self.version=self.lib.__version__
    def __call__(self,z):
        lib=self.lib;tol=1e-10*np.maximum(1.,np.linalg.norm(z,axis=1))
        if self.kind=="cupy":
            p=self.dy@lib.asarray(z).T
            suspect=lib.asnumpy(lib.any(lib.abs(p)<=lib.asarray(tol)[None,:],axis=0))
            x=lib.asnumpy(lib.ascontiguousarray((p>0).T,dtype=lib.uint8))
        else:
            with lib.inference_mode():
                p=self.dy@lib.from_numpy(z).to("cuda",dtype=lib.float64).T
                suspect=(p.abs()<=lib.from_numpy(tol).to("cuda")[None,:]).any(dim=0).cpu().numpy()
                x=np.ascontiguousarray((p>0).T.to(lib.uint8).cpu().numpy())
        if suspect.any():x[suspect]=np.ascontiguousarray((self.y@z[suspect].T>0).T,dtype=np.uint8)
        return scores(*self.edges,x),x

def select_backend(y,edges,folder,identity,blas):
    path=folder/"backend.json";receipt=hardware()
    engines={"cpu":lambda z:gw_block(y,edges,z)};errors={}
    for name in ("cupy","torch"):
        try:engines[name]=GPU(y,edges,name)
        except Exception as e:errors[name]=repr(e)
    if path.exists():
        z=read(path);assert z["identity"]==identity
        name=z["backend"];eng=engines[name]
        if name!="cpu":assert z["device"]==eng.device and z["version"]==eng.version
        r=np.random.default_rng(56119).standard_normal((64,y.shape[1]))
        with threadpool_limits(limits=blas,user_api="blas"):
            v,x=eng(r);vv,xx=engines["cpu"](r)
            np.testing.assert_array_equal(v,vv);np.testing.assert_array_equal(x,xx)
        return z,eng
    r=np.random.default_rng(56119).standard_normal((4096,y.shape[1]))
    trials=[]
    with threadpool_limits(limits=blas,user_api="blas"):
        base=[engines["cpu"](r[k:k+64]) for k in range(0,len(r),64)]
        ev=np.concatenate([a[0] for a in base]);ex=np.concatenate([a[1] for a in base]);del base
        for name,eng in engines.items():
            try:
                eng(r[:64])
                for b in ((64,256,1024) if name=="cpu" else (64,256,1024,2048)):
                    for trial in range(2):
                        t=time.perf_counter();parts=[eng(r[k:k+b]) for k in range(0,len(r),b)];sec=time.perf_counter()-t
                        np.testing.assert_array_equal(np.concatenate([a[0] for a in parts]),ev)
                        np.testing.assert_array_equal(np.concatenate([a[1] for a in parts]),ex)
                        trials.append(dict(backend=name,batch=b,trial=trial+1,seconds=sec,directions=len(r),per_second=len(r)/sec));del parts
            except Exception as e:
                errors[name]=repr(e);trials=[a for a in trials if a["backend"]!=name]
                if name=="cpu":raise
    name,batch=max(sorted({(a["backend"],a["batch"]) for a in trials}),key=lambda t:np.median([a["per_second"] for a in trials if (a["backend"],a["batch"])==t]))
    eng=engines[name]
    z=dict(identity=identity,hardware=receipt,backend=name,batch=batch,trials=trials,rejected_or_unavailable=errors,
      device="CPU" if name=="cpu" else eng.device,version=np.__version__ if name=="cpu" else eng.version)
    dump(path,z);print("backend",identity["graph"],name,batch,receipt,errors,flush=True)
    return z,eng

def run_path(y,raw,prep,edges,prior,g,s,method,limit,gw_batch,blas_threads,identity,path,engine):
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
        if method=="gw":engine(warm.standard_normal((min(gw_batch,64),y.shape[1])))
        elif method in WIDTH:old.batch(prep,y,r,x,st["best"],warm,WIDTH[method])
        elif method in ("random-sweep","centroid-sweep"):
            old.optimize_prepared(prep,y,r,old.tangent(r,warm.normal(size=y.shape[1])))
        last_save=st["seconds"]
        while st["stop"] is None:
            nd=st["directions"];b=st["best"];stable=False
            if nd>=limit:
                st["stop"]="direction_cap";break
            if method=="kmeansnm" and st["rounds"]>=10000:st["stop"]="lloyd_safety_cap";break
            clock=time.perf_counter();cpu=time.process_time();new=[]
            if method=="gw":
                # Split at exact decade checkpoints, so measured batch end is available there.
                nxt=next((10**k for k in range(9) if 10**k>nd),limit)
                size=min(gw_batch,limit-nd,nxt-nd if nxt>nd else limit-nd)
                z=rng.standard_normal((size,y.shape[1]))
                vv,xx=engine(z)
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
                add=min(WIDTH[method],limit-nd)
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
            if new or st["rounds"]%1000==0 or any(nd<10**j<=st["directions"] for j in range(8)):
                events.append([st[k] for k in COLS])
            if stable:st["stop"]="stable"
            if st["seconds"]-last_save>=30 or st["stop"]:
                if events[-1][0]!=st["rounds"]:events.append([st[k] for k in COLS])
                save_checkpoint(path,identity,st,rng,init,r,x,centers,events,records,normals,labels)
                last_save=st["seconds"];print(g,s+1,method,st,flush=True)
        if events[-1][0]!=st["rounds"]:events.append([st[k] for k in COLS])
        save_checkpoint(path,identity,st,rng,init,r,x,centers,events,records,normals,labels)
    return st,events,records,normals,labels

def run(g,method,out,archive,limit=LIMIT,starts_override=None):
    assert g in old.GRAPHS and method in MODES and (method=="gw" or g in SUBSET)
    starts=starts_override if starts_override is not None else (30 if method=="gw" else 3)
    y,raw,prep,edges,prior,ident=input_graph(g)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    folder=Path(archive)/g/method;folder.mkdir(parents=True,exist_ok=True)
    threads=numba.get_num_threads();blas=min(8,threads)
    common=dict(graph=g,stage="ten-million",method=method,factor_sha256=ident["factor_sha256"],graph_sha256=ident["graph_sha256"],
        source_commit=SOURCE_SHA,script_sha256=sha(__file__),machine=platform.node(),threads=threads,
        blas_threads_gw=blas,numpy=np.__version__,numba=numba.__version__,scipy=scipy.__version__,
        starts=starts,direction_cap=limit,elapsed_cap_s=None)
    if method=="gw":cal,engine=select_backend(y,edges,folder,common,blas)
    else:cal=dict(identity=common,hardware=hardware(),backend="cpu-numba-sweep",batch=WIDTH[method],trials=[]);engine=None
    dump(out/"backend.json",cal)
    summary=[];targets=[];paths={}
    for s in range(starts):
        identity=dict(common,start=s+1,backend=cal["backend"],batch=cal["batch"],device=cal.get("device","CPU"),backend_version=cal.get("version",numba.__version__))
        path=folder/f"{s+1:02d}-{method}.npz"
        st,ev,rec,normals,labels=run_path(y,raw,prep,edges,prior,g,s,method,limit,cal["batch"],blas,identity,path,engine)
        a=np.asarray(ev);b=np.asarray(rec);rr=prior[method,s];ref=float(rr["reference"])
        assert st["stop"]=="direction_cap" and st["directions"]==limit
        assert np.all(np.diff(a[:,:5],axis=0)>=-EPS) and np.all(np.diff(a[:,-1])>=-EPS)
        assert np.all(np.diff(b[:,-1])>0) and b[-1,-1]==a[-1,-1]
        for witness,value,norm in zip(labels,b[:,-1],normals):
            x=np.unpackbits(witness)[:len(y)];assert independent_score(raw,x)==value
            proj=y@norm;assert not np.any(np.abs(proj[(proj>0)!=x])>1e-10)
        key=f"{s+1:02d}_{method}"
        for suffix,value in (("events",a),("records",b),("normals",np.asarray(normals)),("labels",np.asarray(labels))):paths[key+"_"+suffix]=value
        summary.append(dict(graph=g,start=s+1,method=method,reference=ref,initial=float(a[0,-1]),best=float(a[-1,-1]),
          quality=100*a[-1,-1]/ref,rounds=st["rounds"],directions=st["directions"],intervals=st["intervals"],seconds=st["seconds"],
          cpu_seconds=st["cpu_seconds"],time_to_best_s=float(b[-1,3]),stop=st["stop"],direction_cap=limit,backend=cal["backend"],
          batch=cal["batch"],checkpoint_sha256=sha(path),historical_cut=float(rr["cut"])))
        if method=="gw":
            for target in TARGETS:
                for kind,c in (("paired",float(prior[target,s]["cut"])),("best-of-30",max(float(prior[target,j]["cut"]) for j in range(30)))):
                    h=np.flatnonzero(b[:,-1]>=c-EPS);hit=len(h)>0;v=b[h[0]] if hit else None
                    targets.append(dict(graph=g,start=s+1,target_method=target,target_kind=kind,target_cut=c,hit=hit,
                      first_direction=int(v[1]) if hit else "",first_observed_seconds=float(v[3]) if hit else "",
                      censor_directions=st["directions"],censor_seconds=st["seconds"],stop=st["stop"]))
        csvout(out/"per_start.csv",summary)
        if targets:csvout(out/"gw_targets.csv",targets)
        tmp=out/"trajectories.tmp.npz";np.savez_compressed(tmp,**paths);os.replace(tmp,out/"trajectories.npz")
        dump(out/"manifest.json",dict(identity=common,complete=s+1==starts,completed_starts=s+1,columns=COLS,record_columns=RECCOLS,
          archive_root=str(folder.resolve()),paths_sha256=sha(out/"trajectories.npz"),summary_sha256=sha(out/"per_start.csv"),
          targets_sha256=sha(out/"gw_targets.csv") if targets else None,backend_sha256=sha(out/"backend.json")))
        print("complete",g,s+1,method,st,flush=True)
    assert len(summary)==starts

def test():
    original_test()
    assert LIMIT%96==64 and LIMIT%32==0
    print("PASS exact 10M budgets and original signed kernels",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--graph")
    p.add_argument("--method",choices=MODES);p.add_argument("--out");p.add_argument("--archive");a=p.parse_args()
    if a.test:test()
    else:run(a.graph,a.method,a.out,a.archive)
