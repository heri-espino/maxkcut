"""E038 four independent runtime comparison reports, with explicit band estimands."""
from __future__ import annotations
import argparse,csv,json
from pathlib import Path
import numpy as np
from experiment038_refined_report import sha,text_sha,new,emit,intro,combine,csvout,reference
from experiment038_parallel_report import METHODS,FOLDERS,COLORS,NAMES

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

def load(artifacts,clock_kind):
    manifests=sorted(artifacts.glob("*/manifest.json"))
    assert len(manifests)==12
    entries={};identities=[];parallel_identities=[]
    for path in manifests:
        m=read(path);ident=m["identity"]
        is_parallel=ident["protocol"]=="budget100s-48-parallel-hs32-v1"
        (parallel_identities if is_parallel else identities).append(ident)
        assert ident["protocol"] in ("budget100s-48-v1","budget100s-48-parallel-hs32-v1") and ident["budget_ns"]==100_000_000_000 and ident["starts"]==48 and m["new_eva_solves"]==0
        assert len(m["records"])==(568 if is_parallel else 2272)
        assert ident["workers"]==(8 if is_parallel else 24)
        for r in m["records"]:
            key=(r["graph"],r["method"],int(r["start"]))
            assert key not in entries and m["shard"]*8<key[2]<=(m["shard"]+1)*8
            entries[key]=(path.parent,r)
    assert len(identities)==len(parallel_identities)==6
    assert all(x==identities[0] for x in identities) and all(x==parallel_identities[0] for x in parallel_identities)
    assert len(entries)==17040
    graphs=sorted({x[0] for x in entries},key=lambda x:int(x[1:]));assert len(graphs)==71
    runs={};ends=np.empty((71,5,48));positive=[];zeros=0;allzero=0;meta={}
    for i,g in enumerate(graphs):
        for k,method in enumerate(METHODS):
            rr=[]
            for j in range(48):
                parent,r=entries[g,method,j+1];path=parent/r["path"];assert sha(path)==r["sha256"]
                with np.load(path,allow_pickle=False) as f:
                    c=f["cut"];wall=f["wall_ns"];cpu=f["cpu_ns"];a=f["attempt"]
                assert len(c)==len(wall)==len(cpu)==len(a) and len(c)>=1
                assert a[0]==0 and a[-1]==r["eligible_attempts"] and (np.diff(a)>0).all()
                assert c[0]==r["initial_cut"] and c[-1]==r["best_cut"] and (np.diff(c)>=-1e-8).all()
                assert wall[0]==cpu[0]==0 and wall[-1]<=100_000_000_000 and (np.diff(wall)>=0).all() and (np.diff(cpu)>=0).all()
                assert r["actual_wall_ns"]>=wall[-1] and r["actual_cpu_ns"]>=cpu[-1] and r["reference"]>0
                assert r["reason"] in ("budget","stable","certified_optimum")
                assert r["reason"]!="stable" or method=="kmeansnm"
                assert r["reason"]!="budget" or r["actual_wall_ns"]>=100_000_000_000
                assert r["reason"]!="certified_optimum" or (r["certified"] and c[-1]>=r["reference"]-1e-8)
                tt=(wall if clock_kind=="seconds" else cpu)/1e9
                actual=r["actual_wall_ns" if clock_kind=="seconds" else "actual_cpu_ns"]/1e9
                ends[i,k,j]=actual
                zeros+=r["zero_wall_increments" if clock_kind=="seconds" else "zero_cpu_increments"]
                allzero+=int(actual==0 and r["eligible_attempts"]>0)
                if np.any(tt>0):positive.append(tt[tt>0].min())
                rr.append((c,tt,float(r["reference"])));meta[i,k,j]=r
            runs[i,k]=rr
    for i in range(71):
        for k in range(1,5):
            np.testing.assert_array_equal([x[0][0] for x in runs[i,k]],[x[0][0] for x in runs[i,0]])
    assert positive
    return graphs,runs,ends,min(positive),zeros,allzero,dict(historical=identities[0],parallel=parallel_identities[0],clock_info=identities[0]["clock_info"]),meta

def main(artifacts,out,clock_kind):
    test()
    graphs,runs,ends,minpos,zeros,allzero,identity,meta=load(artifacts,clock_kind)
    clock=clock_kind;is_cpu=clock=="cpu";xlabel="Post-initial CPU seconds" if is_cpu else "Post-initial elapsed search seconds"
    max_time=100. if clock_kind=="seconds" else max(100.,max(float(t[-1]) for rr in runs.values() for c,t,ref in rr))
    grid=np.unique(np.r_[0.,np.geomspace(minpos,max_time,350),np.linspace(0,max_time,151),max_time])
    shape=(71,5,len(grid))
    mean=np.empty(shape);median=np.empty(shape);q25=np.empty(shape);q75=np.empty(shape);cil=np.empty(shape);cih=np.empty(shape)
    # One common bootstrap index distribution across methods and time within a graph.
    # Per-graph intervals are conditional on that graph/frozen factor.
    for i in range(71):
        w=bootstrap_weights(48,2000,38040+i)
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
    provenance=dict(experiment="038",protocol="budget100s-48-v1",clock=clock,identity=identity,wall_budget_seconds=100,initial_cost_excluded=True,grid_points=len(grid),graph_bootstrap=10000,start_bootstrap=2000,zero_clock_increments=zeros,all_zero_clock_runs=allzero,minimum_positive_observed_seconds=minpos,clock_info=identity["clock_info"],verified_starts=17040)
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
            w=bootstrap_weights(48,2000,38040+i)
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
                r=meta[i,k,j];ft=r["first_cpu_ns" if is_cpu else "first_wall_ns"]
                startup.append(dict(graph=graphs[i],method=METHODS[k],start=j+1,first_attempt_seconds=ft/1e9 if ft>=0 else "",first_improvement_seconds=float(t[hits[0]]) if len(hits) else "",improved=int(bool(len(hits))),stop_seconds=float(ends[i,k,j]),clock_zero_first_attempt=int(ft==0),stop_reason=r["reason"],attempts=r["eligible_attempts"],best_cut=r["best_cut"]))
        csvout(dest/"startup_timing.csv",startup)
        intro(dest,pages,f"Experiment038 | five-method 100s {clock} {stat}",[
            "71 G-set graphs; five algorithms; 48 matched starts each.",
            "GW: Gaussian hyperplanes; HS: random tangent exact sweep.",
            "KMeansNM: antipodal spherical Lloyd; CS: centroid-guided sweep.",
            "Frozen EVA; 100 elapsed seconds or certified/stable stop; PHS32 batches.",
            "Time zero is the already available matched initial cut.",
            "Each path uses completed attempts only; no interpolation.",
            "Stopped paths retain their last incumbent; no extra search.",
            "Graph panels: median and IQR of 48 starts." if med else "Graph panels: mean and 2,000 paired start-bootstrap draws.",
            "Benchmark: median and IQR of 71 graph medians." if med else "Benchmark: mean and 10,000 paired graph-bootstrap draws.",
            "IQR is middle 50% variability, not a confidence interval." if med else "95% pointwise intervals; not simultaneous or population guarantees.",
            "Both clocks recorded per search; historical and PHS32 measured separately.",
            "Graph setup and warm-up excluded; different concurrency, descriptive timing.",
            "First centroid update and online Gaussian proposals are timed.",
            "All candidate scores saved; every strict record partition audited.",
            f"Zero clock increments: {zeros:,}; all-zero paths: {allzero:,}.",
            "CPU quantization retained; zero does not mean instantaneous." if is_cpu else "Historical: 24 single-thread workers; PHS32: 8 workers, 4 threads each.",
            "At t=0 only the initial cut is shown; positive times use observed clocks.",
            "CPU curves use elapsed-capped searches, not equal CPU-budget trials."])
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
                ix=len(grid)-1;sl=slice(0,ix+1)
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
            t=np.sort([x["first_attempt_seconds"] for x in sr if x["first_attempt_seconds"]!=""])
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
        ax.set(xlabel=xlabel,ylabel="Fraction of starts",title="All 3,408 starts per method",xscale="symlog");ax.set_xscale("symlog",linthresh=minpos);ax.legend(fontsize=8)
        emit(dest,pages,fig,"terminal","Terminal search cost")
        fig,axs=new("Observation coverage and stopping reasons",(2,1))
        for k,m in enumerate(NAMES):
            axs[0,0].plot(grid,finished[:,k].sum(axis=0)/(71*48),color=COLORS[k],label=m)
        axs[0,0].set(xlabel=xlabel,ylabel="Fraction of starts stopped",ylim=(0,1.02))
        axs[0,0].legend(fontsize=8)
        for j,reason in enumerate(("budget","stable","certified_optimum")):
            vals=[sum(meta[i,k,s]["reason"]==reason for i in range(71) for s in range(48)) for k in range(5)]
            axs[1,0].bar(np.arange(5)+(j-1)*.25,vals,width=.24,label=reason)
        axs[1,0].set_xticks(range(5),NAMES);axs[1,0].set_ylabel("Starts");axs[1,0].legend(fontsize=8)
        emit(dest,pages,fig,"coverage","Observation coverage and stopping")
        final=np.array([[[100*runs[i,k][s][0][-1]/runs[i,k][s][2] for s in range(48)] for k in range(5)] for i in range(71)])
        csvout(dest/"final_by_graph.csv",[dict(graph=g,method=m,mean=float(final[i,k].mean()),median=float(np.median(final[i,k])),best_of_48=float(final[i,k].max())) for i,g in enumerate(graphs) for k,m in enumerate(METHODS)])
        paired=[]
        for k in range(5):
            for l in range(k):
                for target in (0.01,0.1,1.,10.,100.):
                    d=np.array([np.mean([eval_path(c,t,ref,np.array([target]))[0] for c,t,ref in runs[i,k]])-np.mean([eval_path(c,t,ref,np.array([target]))[0] for c,t,ref in runs[i,l]]) for i in range(71)])
                    lo2,hi2=np.quantile(bw@d,[.025,.975])
                    paired.append(dict(method=METHODS[k],baseline=METHODS[l],seconds=target,mean_difference_pp=float(d.mean()),ci_low=float(lo2),ci_high=float(hi2)))
        csvout(dest/"paired_budget_comparisons.csv",paired)
        fig,axs=new("Best of 48 starts and final typical quality",(3,2))
        for i in range(3):
            ids=np.arange(i*24,min((i+1)*24,71));x=np.arange(len(ids))
            for col in range(2):
                ax=axs[i,col]
                vals=final.max(axis=2) if col==0 else (np.median(final,axis=2) if med else final.mean(axis=2))
                for k,m in enumerate(NAMES):ax.bar(x+(k-2)*.16,vals[ids,k],width=.15,color=COLORS[k],label=m)
                ax.set_xticks(x,[graphs[j] for j in ids],rotation=90,fontsize=5);ax.set_ylabel("Reference attained (%)")
                ax.set_title("Best of 48" if col==0 else "Final "+stat,fontsize=9);reference(ax)
                if i==0 and col==0:ax.legend(fontsize=6,ncol=2)
        emit(dest,pages,fig,"best_of_48","Final solution quality")
        combine(dest,pages,f"Experiment038_{clock}_{stat}_Dashboard.pdf")
        print(clock,stat,"18 verified pages; 71 graph panels",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--clock",choices=("seconds","cpu"),required=True)
    a=p.parse_args();main(a.artifacts,a.output,a.clock)
