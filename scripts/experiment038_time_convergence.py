"""E038 runtime convergence: align observed incumbent step functions by recorded seconds."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import pymupdf as fitz
from experiment038_refined_report import load_data,sha,text_sha,new,emit,intro,legend,line,reference,METHODS,FOLDERS,NAMES,COLORS,STYLES,csvout,verify_page
import matplotlib.pyplot as plt

def evaluate(cut, seconds, ref, grid):
    # Common initial solution available at time zero. Exclude its measured cost.
    # The next candidate is available only after its entire recorded duration.
    t=np.r_[0.,np.cumsum(seconds[1:],dtype=float)]
    q=100*np.maximum.accumulate(cut)/ref
    assert len(t)==len(q) and np.all(np.diff(t)>=0) and np.isfinite(q).all()
    ix=np.searchsorted(t,grid,side="right")-1
    assert (ix>=0).all()
    return q[ix], t[-1]

def test():
    grid=np.array([0.,.1,.249,.25,.749,.75,1.,2.])
    q,t=evaluate(np.array([10.,8.,12.,13.]),np.array([.9,.25,.5,.25]),10.,grid)
    np.testing.assert_array_equal(q,[100,100,100,100,100,120,130,130])
    assert t==1.
    q,t=evaluate(np.array([10.,12.,11.]),np.array([1.,0.,0.]),10.,grid)
    np.testing.assert_array_equal(q,np.full(len(grid),120.))
    assert t==0.
    print("PASS time alignment, no look-ahead, no interpolation, stopped carry-forward",flush=True)

def main(data,export,old,out):
    test()
    graphs,a,z,end=load_data(data);out.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((export/"trajectory_manifest.json").read_text())
    assert manifest["source_manifest_sha256"]==text_sha(data/"storage_manifest.json") and manifest["policy_sha256"]==text_sha(data/"per_start_policy.csv")
    records={x["path"]:x for x in manifest["files"]};assert len(records)==213
    paths={};max_time=0.;min_time=np.inf
    initial_seconds=np.empty((71,3,30));end_seconds=np.empty_like(initial_seconds)
    for i,g in enumerate(graphs):
        for k,folder in enumerate(FOLDERS):
            p=export/folder/"trajectories"/f"{g}.npz";item=records[p.relative_to(export).as_posix()];assert sha(p)==item["sha256"]
            with np.load(p,allow_pickle=False) as f:
                off=f["offsets"];c=f["cut"];s=f["seconds"];ref=float(f["reference"])
                assert len(off)==31 and off[0]==0 and off[-1]==len(c)==len(s) and (np.diff(off)>0).all()
                assert len(c)==item["records"] and ref>0 and np.isfinite(c).all() and np.isfinite(s).all() and (s>=0).all()
                np.testing.assert_array_equal(np.diff(off),a["stop"][i,k,:,-1]+1)
                for j in range(30):
                    v=c[off[j]:off[j+1]];sec=s[off[j]:off[j+1]]
                    np.testing.assert_allclose([100*v.max()/ref,sec.sum()],[a["quality"][i,k,j,-1],a["seconds"][i,k,j,-1]],rtol=1e-10,atol=1e-8)
                    initial_seconds[i,k,j]=sec[0]
                    t=np.cumsum(sec[1:],dtype=float)
                    end_seconds[i,k,j]=t[-1] if len(t) else 0.
                    if len(t) and np.any(t>0):min_time=min(min_time,t[t>0].min())
                max_time=max(max_time,end_seconds[i,k].max())
            paths[i,k]=p
    assert max_time>0 and 0<min_time<=max_time
    # Shared logarithmically dense grid plus linear points. Right-continuous
    # evaluation at every sampled time; no averaging of iteration timestamps.
    grid=np.unique(np.r_[0.,np.geomspace(min_time,max_time,500),np.linspace(0,max_time,301),max_time])
    shape=(71,3,len(grid))
    mean=np.empty(shape);median=np.empty(shape);lo=np.empty(shape);hi=np.empty(shape)
    done=np.empty(shape,dtype=np.int16)
    for (i,k),p in paths.items():
        with np.load(p,allow_pickle=False) as f:
            off=f["offsets"];c=f["cut"];s=f["seconds"];ref=float(f["reference"])
            q=np.asarray([evaluate(c[off[j]:off[j+1]],s[off[j]:off[j+1]],ref,grid)[0] for j in range(30)])
        mean[i,k]=q.mean(axis=0);median[i,k]=np.median(q,axis=0);lo[i,k],hi[i,k]=np.quantile(q,[.25,.75],axis=0)
        done[i,k]=(end_seconds[i,k,:,None]<=grid).sum(axis=0)
        assert np.all(np.diff(q,axis=1)>=-1e-10)
        np.testing.assert_allclose(q[:,-1],a["quality"][i,k,:,-1],atol=1e-9)
    np.testing.assert_allclose(mean[:,:,-1],z["mean"][:,:,end],atol=1e-9)
    np.testing.assert_allclose(median[:,:,-1],z["median"][:,:,end],atol=1e-9)
    assert (done[:,:,-1]==30).all()
    avg=mean.mean(axis=0);med=np.median(median,axis=0)
    boot=np.random.default_rng(3801).integers(0,71,(10000,71))
    weights=np.stack([np.bincount(x,minlength=71) for x in boot])/71
    ci=np.asarray([np.quantile(weights@mean[:,k],[.025,.975],axis=0) for k in range(3)])
    np.savez_compressed(out/"time_convergence.npz",seconds=grid,graphs=np.asarray(graphs),methods=np.asarray(METHODS),mean=mean,median=median,q25=lo,q75=hi,finished=done,initial_seconds=initial_seconds,post_initial_end_seconds=end_seconds,benchmark_mean=avg,benchmark_median=med,mean_ci=ci)
    rows=[dict(method=m,seconds=float(t),mean_quality=float(avg[k,j]),median_quality=float(med[k,j]),mean_ci_low=float(ci[k,0,j]),mean_ci_high=float(ci[k,1,j]),finished_starts=int(done[:,k,j].sum())) for k,m in enumerate(METHODS) for j,t in enumerate(grid)]
    csvout(out/"time_convergence_summary.csv",rows)
    (out/"time_convergence_provenance.json").write_text(json.dumps(dict(experiment="038",source_manifest_sha256=text_sha(data/"storage_manifest.json"),trajectory_manifest_sha256=sha(export/"trajectory_manifest.json"),time_origin="after shared initial cut; exclude measured initial duration",bootstrap_seed=3801,bootstrap_resamples=10000,grid_points=len(grid),max_seconds=max_time,verified_starts=6390),indent=2)+"\n",encoding="utf8")
    pages=[]
    intro(out,pages,"Time-based convergence | interpretation",[
        "Same 71 graphs, 30 starts, three methods; patience 300.",
        "Time zero is the shared feasible initial cut, already available.",
        "The initial cut's measured cost is excluded from these new curves.",
        "Subsequent time is cumulative recorded candidate-search seconds.",
        "A candidate is available only after its measured attempt completes.",
        "No linear interpolation or time averaging across iterations.",
        "Stopped starts retain the final incumbent, not extra computation.",
        "Mean: average across starts, then average across graphs.",
        "Median: median across starts, then median across graphs.",
        "Mean bands: pointwise 95% graph-bootstrap intervals (10,000 draws).",
        "Log-like axes use a linear segment at zero (symmetric log).",
        "Within each graph, all methods share the same time coordinates.",
        "Measured parallel search timings include E037 prefixes; not CPU time.",
        "SDP, initial-cut cost, audit, archive and orchestration are excluded.",
        "Curves describe observed trajectories, not new equal-budget runs.",
        "All 6,390 final cuts and times verified against the original archive."])
    fig,axs=new("Quality versus recorded search time",(2,2))
    for k in range(3):
        for col in range(2):
            line(axs[0,col],grid,avg[k],k,drawstyle="steps-post",lw=1.5)
            axs[0,col].fill_between(grid,ci[k,0],ci[k,1],color=COLORS[k],alpha=.12,step="post")
            line(axs[1,col],grid,med[k],k,drawstyle="steps-post",lw=1.5)
    for j,ax in enumerate(axs.flat):
        ax.set(xlabel="Post-initial search seconds",ylabel="Reference attained (%)",title=("Mean | 95% CI" if j<2 else "Median")+(" | linear" if j%2==0 else " | log-like"))
        if j%2:ax.set_xscale("symlog",linthresh=min_time)
        ax.set_xlim(0,max_time)
    legend(axs[0,0]);emit(out,pages,fig,"time_benchmark","Benchmark mean and median versus time")
    for start in range(0,71,6):
        title=f"{graphs[start]} to {graphs[min(start+5,70)]} | quality versus time"
        fig,axs=new(title)
        for j,ax in enumerate(axs.flat):
            i=start+j
            if i>=71:ax.set_visible(False);continue
            last=float(end_seconds[i].max())
            ix=np.searchsorted(grid,last,side="left")
            ids=slice(0,min(ix+1,len(grid)))
            for k in range(3):
                ax.plot(grid[ids],median[i,k,ids],color=COLORS[k],lw=1.4,drawstyle="steps-post",label=NAMES[k]+" median")
                ax.plot(grid[ids],mean[i,k,ids],color=COLORS[k],ls="--",lw=1.,drawstyle="steps-post",label=NAMES[k]+" mean")
            ax.set(title=graphs[i],xlabel="Post-initial search seconds",ylabel="Quality (%)")
            ax.set_xscale("symlog",linthresh=min_time)
            ax.set_xlim(0,grid[min(ix,len(grid)-1)])
            if j==0:ax.legend(fontsize=6,ncol=2,loc="best")
        emit(out,pages,fig,f"time_graphs_{start//6+1:02d}",title)
    # Keep every original runtime page and replace only previously appended
    # time pages if run again. Reproducible source is the original four figures.
    # Old methods figure retains its original name; new intro must not overwrite it.
    target=out/"Experiment038_Runtime_Dashboard.pdf"
    with fitz.open(old/"Experiment038_Runtime_Dashboard.pdf") as src,fitz.open() as dst:
        assert len(src)>=4
        dst.insert_pdf(src,from_page=0,to_page=3)
        toc=[x for x in src.get_toc() if x[2]<=4]
        for p,title in pages:
            with fitz.open(p) as d:dst.insert_pdf(d)
            toc.append([1,title,len(dst)])
        dst.set_toc(toc);dst.save(target,garbage=4,deflate=True)
        expected=4+len(pages)
    with fitz.open(target) as d,fitz.open(old/"Experiment038_Runtime_Dashboard.pdf") as src:
        assert len(d)==expected==18
        for j,p in enumerate(d):
            verify_page(p,j+1);pix=p.get_pixmap(matrix=fitz.Matrix(.7,.7))
            if j<4:assert pix.samples==src[j].get_pixmap(matrix=fitz.Matrix(.7,.7)).samples
        for j in (4,5,6,17):d[j].get_pixmap(matrix=fitz.Matrix(1.4,1.4)).save(out/f"preview-{j+1}.png")
    # intro helper uses methods.pdf, so publish under a nonconflicting name.
    (out/"figures/methods.pdf").rename(out/"figures/time_methods.pdf")
    print("Verified 18 runtime pages, first 4 unchanged; all 71 graph panels",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--export",type=Path,required=True);p.add_argument("--old-runtime",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    main(a.data,a.export,a.old_runtime,a.output)
