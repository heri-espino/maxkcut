"""E038 four independent runtime comparison reports, with explicit band estimands."""
from __future__ import annotations
import argparse,csv,json
from pathlib import Path
import numpy as np
from experiment038_refined_report import sha,text_sha,new,emit,intro,combine,csvout,reference
from experiment038_four_method_report import METHODS,FOLDERS,COLORS
NAMES=("GW","HS","KMeansNM","CHS","Parallel HS32")
from experiment038_time_convergence import test as historical_timing_test

def read(p):return json.loads(Path(p).read_text(encoding="utf8"))
def csvread(p):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def bootstrap_weights(n,draws,seed):
    rng=np.random.default_rng(seed)
    return np.stack([np.bincount(x,minlength=n) for x in rng.integers(0,n,(draws,n))])/n
def eval_path(c,t,ref,grid):
    # t is cumulative clock seconds, initial solution available at zero.
    # CPU clocks may report zero for work below resolution: do not claim that
    # such work was available before the common initial cut at exactly zero.
    q=100*np.maximum.accumulate(c)/ref
    ix=np.searchsorted(t,grid,side="right")-1;ix[grid==0]=0
    return q[ix]
def test():
    historical_timing_test()
    grid=np.array([0.,.01,.1,.2,1.])
    np.testing.assert_array_equal(eval_path(np.array([1.,2.,3.]),np.array([0.,0.,.2]),1.,grid),[100.,200.,200.,300.,300.])
    w=bootstrap_weights(30,2000,3804);np.testing.assert_allclose(w.sum(axis=1),1)
    print("PASS zero-clock handling, no interpolation, bootstrap weights",flush=True)

def load(data,base,centroid,cpu,clock_kind):
    bm=read(base/"trajectory_manifest.json");cm=read(centroid/"centroid_manifest.json")
    assert bm["source_manifest_sha256"]==cm["source_manifest_sha256"]==text_sha(data/"storage_manifest.json")
    assert bm["policy_sha256"]==text_sha(data/"per_start_policy.csv") and cm["policy_sha256"]==text_sha(centroid/"centroid-sweep/per_start_policy.csv")
    sources=[{x["path"]:x for x in m["files"]} for m in (bm,cm)];assert len(sources[0])==213 and len(sources[1])==71
    rows=csvread(data/"per_start_policy.csv")+csvread(centroid/"centroid-sweep/per_start_policy.csv")
    policy={(x["graph"],x["method"],int(x["start"])):x for x in rows if int(x["patience"])==300};assert len(policy)==8520
    graphs=sorted({x[0] for x in policy},key=lambda x:int(x[1:]));assert len(graphs)==71
    cp=None
    if cpu is not None:
        cp=read(cpu/"cpu_manifest.json");assert cp["verified_starts"]==8520 and cp["identity"]["protocol"]=="fair-runtime-v2"
        assert cp["source_manifest_sha256"]==text_sha(data/"storage_manifest.json")
        assert cp["identity"]["baseline_manifest"]==text_sha(base/"trajectory_manifest.json") and cp["identity"]["centroid_manifest"]==text_sha(centroid/"centroid_manifest.json")
        cf={x["path"]:x for x in cp["files"]};assert len(cf)==284
    runs={};ends=np.empty((71,4,30));positive=[];zeros=0;allzero=0
    for i,g in enumerate(graphs):
        for k,(folder,method) in enumerate(zip(FOLDERS,METHODS)):
            parent=base if k<3 else centroid;path=f"{folder}/trajectories/{g}.npz";item=sources[int(k==3)][path];p=parent/path;assert sha(p)==item["sha256"]
            with np.load(p,allow_pickle=False) as f:off=f["offsets"];c=f["cut"];s=f["seconds"];ref=float(f["reference"])
            assert len(off)==31 and off[0]==0 and off[-1]==len(c)==len(s)==item["records"] and (np.diff(off)>0).all()
            assert np.isfinite(c).all() and np.isfinite(s).all() and (s>=0).all() and ref>0
            if cpu is not None:
                path=f"measurements/{folder}/{g}.npz";p=cpu/path;assert sha(p)==cf[path]["sha256"]
                with np.load(p,allow_pickle=False) as f:
                    assert np.array_equal(f["offsets"],off) and float(f["reference"])==ref
                    clock=f["cpu_ns" if clock_kind=="cpu" else "replay_elapsed_ns"];assert len(clock)==len(c) and np.issubdtype(clock.dtype,np.integer)
            rr=[]
            for j in range(30):
                a,b=map(int,off[j:j+2]);cc=c[a:b];ss=s[a:b];r=policy[g,method,j+1]
                assert len(cc)==int(r["stop"])+1
                np.testing.assert_allclose([100*cc.max()/ref,ss.sum(),100*cc[0]/ref],[float(r[x]) for x in ("quality","seconds","initial")],rtol=1e-10,atol=1e-8)
                tt=np.r_[0.,np.cumsum(ss[1:])] if cpu is None else clock[a:b]/1e9
                assert tt[0]==0 and np.isfinite(tt).all() and (np.diff(tt)>=0).all()
                zeros+=int((np.diff(tt)==0).sum());allzero+=int(tt[-1]==0)
                ends[i,k,j]=tt[-1]
                if np.any(tt>0):positive.append(tt[tt>0].min())
                rr.append((cc,tt,ref))
            runs[i,k]=rr
    for i in range(71):
        for k in range(1,4):np.testing.assert_allclose([r[0][0]/r[2] for r in runs[i,k]],[r[0][0]/r[2] for r in runs[i,0]],atol=1e-9,rtol=0)
    assert positive and ends.max()>0
    return graphs,runs,ends,min(positive),zeros,allzero,cp

def main(data,base,centroid,cpu,phs,out,clock_kind):
    from experiment038_parallel_report import METHODS,FOLDERS,COLORS,NAMES
    test()
    assert cpu is not None and clock_kind in ("seconds","cpu")
    graphs,runs,ends,minpos,zeros,allzero,cp=load(data,base,centroid,cpu,clock_kind)
    pm=read(phs/"parallel_manifest.json");assert pm["source_manifest_sha256"]==text_sha(data/"storage_manifest.json")
    pf={x["path"]:x for x in pm["files"]};assert len(pf)==71
    newends=np.empty((71,1,30))
    for i,g in enumerate(graphs):
        rel=f"parallel-sweep32/trajectories/{g}.npz";path=phs/rel;assert sha(path)==pf[rel]["sha256"]
        with np.load(path,allow_pickle=False) as z:
            off=z["offsets"];c=z["cut"];ref=float(z["reference"]);tt=z["cpu_ns" if clock_kind=="cpu" else "replay_elapsed_ns"]/1e9
        assert len(off)==31 and off[-1]==len(c)==len(tt)
        rr=[]
        for j in range(30):
            a,b=map(int,off[j:j+2]);cc=c[a:b];ts=tt[a:b]
            assert ts[0]==0 and np.all(np.diff(ts)>=0) and abs(cc[0]/ref-runs[i,0][j][0][0]/runs[i,0][j][2])<1e-9
            zeros+=int((np.diff(ts)==0).sum());allzero+=int(ts[-1]==0)
            if np.any(ts>0):minpos=min(minpos,float(ts[ts>0].min()))
            newends[i,0,j]=ts[-1];rr.append((cc,ts,ref))
        runs[i,4]=rr
    ends=np.concatenate((ends,newends),axis=1)
    clock=clock_kind;is_cpu=clock=="cpu";xlabel="Post-initial CPU seconds" if is_cpu else "Post-initial elapsed search seconds"
    max_time=float(ends.max())
    grid=np.unique(np.r_[0.,np.geomspace(minpos,max_time,350),np.linspace(0,max_time,151),max_time])
    shape=(71,5,len(grid))
    mean=np.empty(shape);median=np.empty(shape);q25=np.empty(shape);q75=np.empty(shape);cil=np.empty(shape);cih=np.empty(shape)
    # One common bootstrap index distribution across methods and time within a graph.
    # Per-graph intervals are conditional on that graph/frozen factor.
    for i in range(71):
        w=bootstrap_weights(30,2000,38040+i)
        for k in range(5):
            rr=runs[i,k];q=np.array([eval_path(c,t,ref,grid) for c,t,ref in rr])
            assert np.all(np.diff(q,axis=1)>=-1e-10)
            np.testing.assert_allclose(q[:,-1],[100*c.max()/ref for c,t,ref in rr],atol=1e-9)
            mean[i,k]=q.mean(axis=0);median[i,k]=np.median(q,axis=0)
            q25[i,k],q75[i,k]=np.quantile(q,[.25,.75],axis=0)
            cil[i,k],cih[i,k]=np.quantile(w@q,[.025,.975],axis=0)
    bw=bootstrap_weights(71,10000,3801)
    bmean=mean.mean(axis=0);bmed=np.median(median,axis=0)
    biqr=np.quantile(median,[.25,.75],axis=0)
    bci=np.array([np.quantile(bw@mean[:,k],[.025,.975],axis=0) for k in range(5)])
    finished=(ends[...,None]<=grid).sum(axis=2);finished[:,:,0]=0
    # Counts at t=0 are conventionally zero unless a run needed no post-initial work;
    # all runs in this benchmark require at least one real attempt.
    provenance=dict(experiment="038",protocol="fair-runtime-v2",clock=clock,source_manifest_sha256=text_sha(data/"storage_manifest.json"),baseline_manifest_sha256=text_sha(base/"trajectory_manifest.json"),centroid_manifest_sha256=text_sha(centroid/"centroid_manifest.json"),cpu_manifest_sha256=text_sha(cpu/"cpu_manifest.json") if cpu else None,initial_cost_excluded=True,grid_points=len(grid),graph_bootstrap=10000,start_bootstrap=2000,zero_clock_increments=zeros,all_zero_clock_runs=allzero,minimum_positive_observed_seconds=minpos,clock_info=cp["identity"]["clock_info"] if cp else None,verified_starts=10650,parallel_manifest_sha256=text_sha(phs/'parallel_manifest.json'),parallel_workers=8,parallel_threads=4)
    out.mkdir(parents=True,exist_ok=True)
    for stat in ("median","mean"):
        dest=out/f"{clock}-{stat}";dest.mkdir(exist_ok=True);pages=[]
        med=stat=="median"
        center=median if med else mean;low=q25 if med else cil;high=q75 if med else cih
        bc=bmed if med else bmean;bl=biqr[0] if med else bci[:,0];bh=biqr[1] if med else bci[:,1]
        band="IQR" if med else "95% pointwise bootstrap CI"
        np.savez_compressed(dest/"curves.npz",seconds=grid,graphs=np.array(graphs),methods=np.array(METHODS),center=center,low=low,high=high,benchmark_center=bc,benchmark_low=bl,benchmark_high=bh,finished=finished,terminal_seconds=ends)
        (dest/"provenance.json").write_text(json.dumps(dict(provenance,statistic=stat,band=band),indent=2)+"\n",encoding="utf8")
        csvout(dest/"benchmark.csv",[dict(method=m,seconds=float(t),center=float(bc[k,j]),low=float(bl[k,j]),high=float(bh[k,j]),finished_starts=int(finished[:,k,j].sum())) for k,m in enumerate(METHODS) for j,t in enumerate(grid)])
        # The terminal timing statistic uses the same nested weighting and band.
        timing_rows=[]
        for i,g in enumerate(graphs):
            w=bootstrap_weights(30,2000,38040+i)
            for k,m in enumerate(METHODS):
                t=ends[i,k];v=np.median(t) if med else t.mean();l,h=np.quantile(t if med else w@t,[.25,.75] if med else [.025,.975])
                timing_rows.append(dict(scope=g,method=m,center_seconds=float(v),low_seconds=float(l),high_seconds=float(h)))
        terminal=[]
        for k,m in enumerate(METHODS):
            x=np.median(ends[:,k],axis=1) if med else ends[:,k].mean(axis=1)
            v=np.median(x) if med else x.mean();l,h=np.quantile(x if med else bw@x,[.25,.75] if med else [.025,.975])
            row=dict(scope="benchmark",method=m,center_seconds=float(v),low_seconds=float(l),high_seconds=float(h));terminal.append(row);timing_rows.append(row)
        csvout(dest/"terminal_timing.csv",timing_rows)
        startup=[]
        for (i,k),rr in runs.items():
            for j,(c,t,ref) in enumerate(rr):
                hits=np.flatnonzero(c>c[0]+1e-8)
                startup.append(dict(graph=graphs[i],method=METHODS[k],start=j+1,first_attempt_seconds=float(t[1]),first_improvement_seconds=float(t[hits[0]]) if len(hits) else "",improved=int(bool(len(hits))),stop_seconds=float(t[-1]),clock_zero_first_attempt=int(t[1]==0)))
        csvout(dest/"startup_timing.csv",startup)
        intro(dest,pages,f"Experiment038 | five-method {clock} {stat}",[
            "71 G-set graphs; five algorithms; 30 matched starts each.",
            "GW: Gaussian hyperplanes; HS: random tangent exact sweep.",
            "KMeansNM: antipodal spherical Lloyd; CS: centroid-guided sweep.",
            "Same frozen EVA; PHS32 patience 300 batches, others 300 rounds.",
            "Time zero is the already available matched initial cut.",
            "Each path uses completed attempts only; no interpolation.",
            "Stopped paths retain their last incumbent; no extra search.",
            "Graph panels: median and IQR of 30 starts." if med else "Graph panels: mean and 2,000 paired start-bootstrap draws.",
            "Benchmark: median and IQR of 71 graph medians." if med else "Benchmark: mean and 10,000 paired graph-bootstrap draws.",
            "IQR is middle 50% variability, not a confidence interval." if med else "95% pointwise intervals; not simultaneous or population guarantees.",
            "Both clocks come from the same controlled replay of four historical arms; PHS32 measured separately.",
            "Graph preparation and warm-up excluded for every method.",
            "First centroid update and online Gaussian proposals are timed.",
            "Historical paths exactly replayed; new PHS batch winners independently audited.",
            f"Zero clock increments: {zeros:,}; all-zero paths: {allzero:,}.",
            "CPU quantization retained; zero does not mean instantaneous." if is_cpu else "Different worker/thread configurations; elapsed comparisons are descriptive.",
            "At t=0 only the initial cut is shown; positive times use observed clocks.",
            "Linear and log-like time axes; all five methods share each axis."])
        fig,axs=new(f"Benchmark | {stat} and {band}",(2,1))
        for j,ax in enumerate(axs.flat):
            for k,m in enumerate(NAMES):
                ax.plot(grid,bc[k],color=COLORS[k],label=m,lw=1.45,drawstyle="steps-post")
                ax.fill_between(grid,bl[k],bh[k],color=COLORS[k],alpha=.12,step="post")
            ax.set(xlabel=xlabel,ylabel="Best-known cut attained (%)",title="Linear time" if j==0 else "Log-like time")
            if j:ax.set_xscale("symlog",linthresh=minpos)
            ax.set_xlim(0,max_time)
            if j==0:ax.legend(fontsize=8,ncol=2)
        emit(dest,pages,fig,"benchmark","Benchmark convergence")
        for i in range(0,71,6):
            title=f"{graphs[i]} to {graphs[min(i+5,70)]} | {stat} and {band}"
            fig,axs=new(title)
            for j,ax in enumerate(axs.flat):
                n=i+j
                if n>=71:ax.set_visible(False);continue
                last=max(float(ends[n].max()),minpos);ix=min(int(np.searchsorted(grid,last,side="left")),len(grid)-1);sl=slice(0,ix+1)
                for k,m in enumerate(NAMES):
                    ax.plot(grid[sl],center[n,k,sl],color=COLORS[k],label=m,lw=1.25,drawstyle="steps-post")
                    ax.fill_between(grid[sl],low[n,k,sl],high[n,k,sl],color=COLORS[k],alpha=.12,step="post")
                ax.set(title=graphs[n],xlabel=xlabel,ylabel="Quality (%)",xlim=(0,grid[ix]))
                ax.set_xscale("symlog",linthresh=minpos)
                if j==0:ax.legend(fontsize=6,ncol=2)
            emit(dest,pages,fig,f"graphs_{i//6+1:02d}",title)
        fig,axs=new("Startup latency versus first strict improvement",(2,1))
        for k,m in enumerate(NAMES):
            sr=[x for x in startup if x["method"]==METHODS[k]]
            t=np.sort([x["first_attempt_seconds"] for x in sr])
            axs[0,0].step(t,np.arange(1,len(t)+1)/len(sr),where="post",color=COLORS[k],label=m)
            t=np.sort([x["first_improvement_seconds"] for x in sr if x["improved"]])
            if len(t):axs[1,0].step(t,np.arange(1,len(t)+1)/len(sr),where="post",color=COLORS[k],label=m)
        for j,ax in enumerate(axs.flat):
            ax.set(xlabel=xlabel,ylabel="Fraction of all starts",title="First completed attempt" if j==0 else "First strict cut improvement",ylim=(0,1.02))
            ax.set_xscale("symlog",linthresh=minpos)
            ax.legend(fontsize=8,ncol=2)
        emit(dest,pages,fig,"startup","Startup and first improvement")
        fig,axs=new(f"Terminal search cost | {stat} and {band}",(2,1))
        ax=axs[0,0]
        for k,row in enumerate(terminal):
            v=row["center_seconds"];l=row["low_seconds"];h=row["high_seconds"]
            ax.plot([l,h],[k,k],color=COLORS[k],lw=2);ax.plot(v,k,"o",color=COLORS[k])
        ax.set_yticks(range(5),NAMES);ax.set(xlabel=xlabel,title="Benchmark terminal cost")
        ax.set_xscale("symlog",linthresh=minpos)
        ax=axs[1,0]
        for k,m in enumerate(NAMES):
            x=np.sort(ends[:,k].ravel());ax.step(x,np.arange(1,len(x)+1)/len(x),where="post",color=COLORS[k],label=m)
        ax.set(xlabel=xlabel,ylabel="Fraction of starts",title="All 2,130 starts per method",xscale="symlog");ax.set_xscale("symlog",linthresh=minpos);ax.legend(fontsize=8)
        emit(dest,pages,fig,"terminal","Terminal search cost")
        combine(dest,pages,f"Experiment038_{clock}_{stat}_Dashboard.pdf")
        print(clock,stat,"16 verified pages; 71 graph panels",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("data","baseline","centroid","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--cpu",type=Path,required=True);p.add_argument("--clock",choices=("seconds","cpu"),required=True);p.add_argument("--parallel",type=Path,required=True);a=p.parse_args();main(a.data,a.baseline,a.centroid,a.cpu,a.parallel,a.output,a.clock)
