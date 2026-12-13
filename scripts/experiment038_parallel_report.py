"""Four-method E038 dashboards from verified archived starts; preserves original three-method PDFs."""
from __future__ import annotations
import argparse,csv,json
from pathlib import Path
import numpy as np
from experiment038_refined_report import load_data,sha,text_sha,new,emit,intro,combine,csvout,reference
from experiment038_time_convergence import evaluate,test as timing_test
METHODS=("gw","random-sweep","kmeansnm","centroid-sweep","parallel-sweep32")
FOLDERS=("gw","hs","kmeansnm","centroid-sweep","parallel-sweep32")
NAMES=("GW","HS","KMeansNM","Centroid Sweep","Parallel HS32")
COLORS=("#4477AA","#228833","#AA3377","#CC6677","#AA8800")
P=(5,10,20,50,100,150,200,250,300)
def draw(ax,x,y,k,**kw):
    ax.plot(x,y,color=COLORS[k],label=NAMES[k],**kw)
def main(data,base,cs,phs,out):
    timing_test()
    graphs,a,z,end=load_data(data)
    bm=json.loads((base/"trajectory_manifest.json").read_text());cm=json.loads((cs/"centroid_manifest.json").read_text())
    assert bm["source_manifest_sha256"]==cm["source_manifest_sha256"]==text_sha(data/"storage_manifest.json")
    assert bm["policy_sha256"]==text_sha(data/"per_start_policy.csv")
    assert cm["policy_sha256"]==text_sha(cs/"centroid-sweep/per_start_policy.csv")
    with (cs/"centroid-sweep/per_start_policy.csv").open(newline="",encoding="utf8") as f:rows=list(csv.DictReader(f))
    cr={(x["graph"],int(x["start"]),int(x["patience"])):x for x in rows};assert len(cr)==len(rows)==71*30*9
    pm=json.loads((phs/"parallel_manifest.json").read_text())
    assert pm["source_manifest_sha256"]==bm["source_manifest_sha256"]
    assert pm["policy_sha256"]==text_sha(phs/"parallel-sweep32/per_start_policy.csv")
    with (phs/"parallel-sweep32/per_start_policy.csv").open(newline="",encoding="utf8") as f:pr=list(csv.DictReader(f))
    pp={(x["graph"],int(x["start"]),int(x["patience"])):x for x in pr};assert len(pp)==len(pr)==71*30*9
    fields=("quality","seconds","stop","intervals")
    v={key:np.concatenate((a[key],np.array([[[float(cr[g,s,p][key]) for p in P] for s in range(1,31)] for g in graphs])[:,None],np.array([[[float(pp[g,s,p][key]) for p in P] for s in range(1,31)] for g in graphs])[:,None]),axis=1) for key in fields}
    files=[{x["path"]:x for x in m["files"]} for m in (bm,cm,pm)];assert len(files[0])==213 and len(files[1])==len(files[2])==71
    runs={};max_time=0.;min_time=np.inf;max_attempt=int(v["stop"][...,-1].max())
    for i,g in enumerate(graphs):
        for k,folder in enumerate(FOLDERS):
            parent=base if k<3 else cs if k==3 else phs;p=parent/folder/"trajectories"/f"{g}.npz";item=files[max(0,k-2)][p.relative_to(parent).as_posix()]
            assert sha(p)==item["sha256"]
            with np.load(p,allow_pickle=False) as f:
                off=f["offsets"];c=f["cut"];s=f["seconds"];ref=float(f["reference"])
                assert len(off)==31 and off[0]==0 and off[-1]==len(c)==len(s)==item["records"] and (np.diff(off)>0).all() and ref>0
                assert np.isfinite(c).all() and np.isfinite(s).all() and (s>=0).all()
                rr=[]
                for j in range(30):
                    cc=c[off[j]:off[j+1]];ss=s[off[j]:off[j+1]]
                    assert len(cc)==int(v["stop"][i,k,j,-1])+1
                    np.testing.assert_allclose([100*cc.max()/ref,ss.sum()],[v["quality"][i,k,j,-1],v["seconds"][i,k,j,-1]],rtol=1e-10,atol=1e-8)
                    if k==3:np.testing.assert_allclose(100*cc[0]/ref,float(cr[g,j+1,300]["initial"]),atol=1e-8)
                    tt=np.cumsum(ss[1:])
                    if len(tt):
                        max_time=max(max_time,tt[-1]);positive=tt[tt>0]
                        if len(positive):min_time=min(min_time,positive.min())
                    rr.append((cc,ss,ref))
                runs[i,k]=rr
    assert max_time>0 and min_time>0
    # Check matched initial cuts across all five arms.
    for i in range(71):
        for k in range(1,5):
            np.testing.assert_allclose([x[0][0] for x in runs[i,k]],[x[0][0] for x in runs[i,0]],atol=1e-7,rtol=0)
    timegrid=np.unique(np.r_[0.,np.geomspace(min_time,max_time,500),np.linspace(0,max_time,301)])
    attemptgrid=np.arange(max_attempt+1)
    boot=np.random.default_rng(3801).integers(0,71,(10000,71));weights=np.stack([np.bincount(x,minlength=71) for x in boot])/71
    def aggregate(grid,by_time):
        shape=(71,5,len(grid));mu=np.empty(shape);md=np.empty(shape);lo=np.empty(shape);hi=np.empty(shape)
        for (i,k),rr in runs.items():
            q=np.array([evaluate(c,s,ref,grid)[0] if by_time else 100*np.maximum.accumulate(c)[np.minimum(grid,len(c)-1)]/ref for c,s,ref in rr])
            assert np.all(np.diff(q,axis=1)>=-1e-10)
            np.testing.assert_allclose(q[:,-1],v["quality"][i,k,:,-1],atol=1e-8)
            mu[i,k]=q.mean(axis=0);md[i,k]=np.median(q,axis=0);lo[i,k],hi[i,k]=np.quantile(q,[.25,.75],axis=0)
        avg=mu.mean(axis=0);med=np.median(md,axis=0)
        ix=np.unique(np.r_[np.linspace(0,len(grid)-1,min(501,len(grid)),dtype=int),len(grid)-1])
        ci=np.array([np.quantile(weights@mu[:,k,ix],[.025,.975],axis=0) for k in range(5)])
        return mu,md,lo,hi,avg,med,ix,ci
    for by_time,grid,folder in ((False,attemptgrid,"median"),(True,timegrid,"runtime")):
        dest=out/folder;dest.mkdir(parents=True,exist_ok=True);pages=[]
        mu,md,lo,hi,avg,med,ix,ci=aggregate(grid,by_time)
        np.savez_compressed(dest/"five_method_convergence.npz",x=grid,graphs=np.array(graphs),methods=np.array(METHODS),mean=mu,median=md,q25=lo,q75=hi,benchmark_mean=avg,benchmark_median=med,ci_indices=ix,mean_ci=ci)
        csvout(dest/"five_method_convergence.csv",[dict(method=m,x=float(grid[j]),mean=float(avg[k,j]),median=float(med[k,j]),ci_low=float(ci[k,0,l]),ci_high=float(ci[k,1,l])) for k,m in enumerate(METHODS) for l,j in enumerate(ix)])
        xlabel="Post-initial search seconds" if by_time else "Round (PHS32 = 32 directions)"
        intro(dest,pages,"Experiment038 | five-method comparison",[
            "71 G-set graphs, 30 matched starts, frozen EVA factors.",
            "GW: independent Gaussian normal; keep best original signed cut.",
            "HS: random tangent exact semicircle sweep; strict cut acceptance.",
            "KMeansNM: antipodal spherical Lloyd; retain best original cut.",
            "CS: normalized centroid difference guides the tangent sweep.",
            "CS uses a random direction after rejection, including first attempt.",
            "Centroid cost is included in measured CS search seconds.",
            "PHS32 uses 32 frozen-incumbent tangents per batch; strict best wins.",
            "Patience 300 and cap 5,000 in rounds (PHS32 batches); KM stability.",
            "Time zero is the shared initial cut; no SDP or initial cost.",
            "Time curves use completed attempts only; no future information.",
            "Stopped starts carry forward the last incumbent.",
            "Median of graph medians; mean of graph means; equal graph weights.",
            "Mean bands: pointwise 95% graph bootstrap; 10,000 resamples.",
            "Original three methods retain historical measured timings.",
            "Recorded search seconds are not workflow wall time or CPU time.",
            "Historical/new timing concurrency differs; descriptive only."])
        fig,axs=new("Five methods | mean and median convergence",(2,2))
        for k in range(5):
            for col in range(2):
                draw(axs[0,col],grid,avg[k],k,lw=1.4)
                axs[0,col].fill_between(grid[ix],ci[k,0],ci[k,1],color=COLORS[k],alpha=.10)
                draw(axs[1,col],grid,med[k],k,lw=1.4)
        for j,ax in enumerate(axs.flat):
            ax.set(xlabel=xlabel,ylabel="Reference attained (%)",title=("Mean | 95% CI" if j<2 else "Median")+(" | linear" if j%2==0 else " | log-like"))
            if j%2:ax.set_xscale("symlog",linthresh=min_time if by_time else 1)
        axs[0,0].legend(fontsize=7);emit(dest,pages,fig,"five_benchmark","Benchmark mean and median")
        # Separate median (solid) and mean (dashed) with same method colors.
        for i in range(0,71,6):
            title=f"{graphs[i]} to {graphs[min(i+5,70)]} | five methods";fig,axs=new(title)
            for j,ax in enumerate(axs.flat):
                n=i+j
                if n>=71:ax.set_visible(False);continue
                for k in range(5):
                    ax.plot(grid,md[n,k],color=COLORS[k],lw=1.3,label=NAMES[k])
                    ax.plot(grid,mu[n,k],color=COLORS[k],lw=.85,ls="--")
                ax.set(title=graphs[n],xlabel=xlabel,ylabel="Quality (%)")
                if by_time:ax.set_xscale("symlog",linthresh=min_time)
                if j==0:ax.legend(fontsize=6,ncol=2,title="Solid median / dashed mean",title_fontsize=6)
            emit(dest,pages,fig,f"five_graphs_{i//6+1:02d}",title)
        # Graphwise final best / median; also report timing and patience.
        fig,axs=new("Final quality | best and median of 30",(3,2))
        for i in range(3):
            ids=np.arange(i*24,min((i+1)*24,71));x=np.arange(len(ids))
            for col,fn in ((0,np.max),(1,np.median)):
                ax=axs[i,col]
                for k in range(5):ax.bar(x+(k-2)*.16,fn(v["quality"][ids,k,:,-1],axis=1),width=.15,color=COLORS[k],label=NAMES[k])
                ax.set_xticks(x,[graphs[j] for j in ids],rotation=90,fontsize=5);ax.set_ylabel("Quality (%)");reference(ax);ax.set_title("Best" if col==0 else "Median",fontsize=9)
                if i==0 and col==0:ax.legend(fontsize=6,ncol=2)
        emit(dest,pages,fig,"five_final","Final best and median")
        fig,axs=new("Five methods | patience and search cost")
        for k in range(5):
            q=v["quality"][:,k];s=v["seconds"][:,k];mt=s.mean(axis=(0,1));mdt=np.median(np.median(s,axis=1),axis=0)
            qm=q.mean(axis=(0,1));qmed=np.median(np.median(q,axis=1),axis=0)
            for ax,x,y in ((axs[0,0],P,qmed),(axs[0,1],P,qm),(axs[1,0],P,mdt),(axs[1,1],P,mt),(axs[2,0],mt,qm),(axs[2,1],mdt,qmed)):draw(ax,x,y,k,marker=".",lw=1.1)
        for ax,x,y in zip(axs.flat,("Patience (rounds)","Patience (rounds)","Patience (rounds)","Patience (rounds)","Mean seconds","Median seconds"),("Median quality (%)","Mean quality (%)","Median seconds","Mean seconds","Mean quality (%)","Median quality (%)")):ax.set(xlabel=x,ylabel=y)
        for ax in axs[2]:ax.set_xscale("log")
        axs[0,0].legend(fontsize=7);emit(dest,pages,fig,"five_patience","Patience and search cost")
        # Avoid replacing original three-method figure named methods.pdf.
        p=dest/"figures/methods.pdf";newpath=p.with_name("five_methods.pdf");p.rename(newpath);pages[0]=(newpath,pages[0][1])
        combine(dest,pages,f"Experiment038_Five_Method_{'Runtime' if by_time else 'Median'}_Dashboard.pdf")
    # Full appendix companion: comparable direction effort and best-of-30 shortfall.
    dest=out/"median";extra=[]
    intro(dest,extra,"Experiment038 | Parallel HS32 effort",[
        "71 graphs; five methods; 30 matched initial cuts.",
        "One PHS32 round is 32 directions, not one serial proposal.",
        "All 32 proposals are credited at batch completion.",
        "Lloyd counts assignments, not random directions.",
        "Historical and new timing concurrency differs; descriptive only."])
    direction_end=max((32 if k==4 else 1)*(len(c)-1) for (i,k),rr in runs.items() for c,ss,ref in rr)
    dg=np.unique(np.r_[0,np.arange(1,101),np.geomspace(1,direction_end,501).astype(int),direction_end])
    dq=np.empty((71,5,len(dg)));dm=np.empty_like(dq)
    for (i,k),rr in runs.items():
        q=np.array([100*np.maximum.accumulate(c)[np.minimum(dg//(32 if k==4 else 1),len(c)-1)]/ref for c,ss,ref in rr])
        dq[i,k]=q.mean(axis=0);dm[i,k]=np.median(q,axis=0)
    np.savez_compressed(dest/"direction_convergence.npz",directions=dg,graphs=np.array(graphs),methods=np.array(METHODS),mean=dq,median=dm)
    fig,axs=new("Convergence by completed directions / assignments",(2,1))
    for k,m in enumerate(METHODS):
        avg=dq[:,k].mean(axis=0);lo,hi=np.quantile(weights@dq[:,k],[.025,.975],axis=0)
        axs[0,0].plot(dg,avg,color=COLORS[k],label=NAMES[k]);axs[0,0].fill_between(dg,lo,hi,color=COLORS[k],alpha=.1)
        axs[1,0].plot(dg,np.median(dm[:,k],axis=0),color=COLORS[k],label=NAMES[k])
    for j,ax in enumerate(axs.flat):
        ax.set(xscale="symlog",xlabel="Completed directions / Lloyd assignments",ylabel="Reference attained (%)",title="Mean and 95% CI" if j==0 else "Median of graph medians")
        ax.legend(fontsize=7)
    emit(dest,extra,fig,"direction_effort","Direction and assignment convergence")
    finals=v["quality"][...,-1];best=finals.max(axis=2)
    csvout(dest/"best_of_30.csv",[dict(graph=g,method=m,best_quality=float(best[i,k]),shortfall_pp=float(100-best[i,k]),median_quality=float(np.median(finals[i,k])),mean_quality=float(finals[i,k].mean())) for i,g in enumerate(graphs) for k,m in enumerate(METHODS)])
    for shortfall in (False,True):
        fig,axs=new("Best of 30 | "+("reference shortfall" if shortfall else "reference attained"),(3,1))
        for i,ax in enumerate(axs.flat):
            ids=np.arange(i*24,min((i+1)*24,71));x=np.arange(len(ids))
            for k,m in enumerate(METHODS):
                yy=100-best[ids,k] if shortfall else best[ids,k]
                ax.bar(x+(k-2)*.16,yy,width=.15,color=COLORS[k],label=NAMES[k])
            ax.set_xticks(x,[graphs[j] for j in ids],rotation=90,fontsize=6)
            ax.set_ylabel("Shortfall (pp)" if shortfall else "Reference attained (%)")
            ax.axhline(0 if shortfall else 100,color="#555555",ls="--",lw=.7)
            if i==0:ax.legend(fontsize=6,ncol=2)
        slug="best_of_30_shortfall" if shortfall else "best_of_30"
        emit(dest,extra,fig,slug,slug.replace("_"," "))
    combine(dest,extra,"Experiment038_Effort_and_Best_of_30.pdf")
    import fitz,shutil
    full=out/"full_dashboard";full.mkdir(exist_ok=True)
    with fitz.open() as pdf:
        for path in (dest/"Experiment038_Five_Method_Median_Dashboard.pdf",dest/"Experiment038_Effort_and_Best_of_30.pdf"):
            with fitz.open(path) as src:pdf.insert_pdf(src)
        pdf.save(full/"Experiment038_Five_Method_Dashboard_Appendix.pdf",garbage=4,deflate=True)
    shutil.copytree(dest/"figures",full/"figures",dirs_exist_ok=True)
    shutil.copy2(dest/"best_of_30.csv",full/"best_of_30.csv")
    shutil.copy2(dest/"direction_convergence.npz",full/"direction_convergence.npz")
    dest=out/"parallel-sweep32";dest.mkdir(exist_ok=True);pages=[]
    intro(dest,pages,"Experiment038 | Parallel HS32",[
        "30 paired starts per graph; 71 canonical G-set graphs.",
        "Each faint line is an observed incumbent path (alpha 0.30).",
        "Solid black: median; dashed gray: mean of 30 starts.",
        "Stopped paths are carried forward only for aggregate statistics.",
        "32 exact signed arcs from a frozen incumbent; choose best strict gain.",
        "Cut improvement, not inertia improvement, determines acceptance.",
        "Patience 300 batches; 5,000-batch cap; original signed objective."])
    for i in range(0,71,4):
        title=f"Parallel HS32 | {graphs[i]} to {graphs[min(i+3,70)]}";fig,axs=new(title,(2,2))
        for j,ax in enumerate(axs.flat):
            n=i+j
            if n>=71:ax.set_visible(False);continue
            rr=runs[n,4];length=max(len(c) for c,s,ref in rr);qs=[]
            for c,s,ref in rr:
                q=100*np.maximum.accumulate(c)/ref
                ax.plot(q,color=COLORS[4],alpha=.3,lw=.65,rasterized=True)
                qs.append(np.pad(q,(0,length-len(q)),mode="edge"))
            ax.plot(np.median(qs,axis=0),color="#111111",lw=1.6,label="Median")
            ax.plot(np.mean(qs,axis=0),color="#555555",ls="--",lw=1.5,label="Mean")
            reference(ax);ax.set(title=graphs[n],xlabel="Batch (32 directions)",ylabel="Quality (%)")
            if j==0:ax.legend(fontsize=8)
        emit(dest,pages,fig,f"graphs_{i//4+1:02d}",title)
    combine(dest,pages,"Experiment038_parallel_sweep32_Trajectories.pdf")
    outrows=[];paired=[]
    for k,m in enumerate(METHODS):
        for j,p in enumerate(P):
            q=v["quality"][:,k,:,j];s=v["seconds"][:,k,:,j];gm=q.mean(axis=1);lo,hi=np.quantile(weights@gm,[.025,.975])
            outrows.append(dict(method=m,patience=p,mean_quality=gm.mean(),median_quality=np.median(np.median(q,axis=1)),mean_ci_low=lo,mean_ci_high=hi,mean_best_of_30=q.max(axis=1).mean(),mean_seconds=s.mean(),median_seconds=np.median(np.median(s,axis=1)),sum_seconds=s.sum(),mean_attempts=v["stop"][:,k,:,j].mean(),mean_directions_or_assignments=v["stop"][:,k,:,j].mean()*(32 if k==4 else 1),mean_intervals=v["intervals"][:,k,:,j].mean()))
            if k==4:
                for l in range(4):
                    delta=gm-v["quality"][:,l,:,j].mean(axis=1);lo,hi=np.quantile(weights@delta,[.025,.975])
                    paired.append(dict(patience=p,baseline=METHODS[l],mean_difference_pp=delta.mean(),ci_low=lo,ci_high=hi,wins=int((delta>1e-9).sum()),ties=int((abs(delta)<=1e-9).sum()),losses=int((delta< -1e-9).sum())))
    csvout(out/"five_method_summary.csv",outrows);csvout(out/"parallel_paired_comparisons.csv",paired)
    print("Verified five methods, 8,520 starts, original results unchanged",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--baseline",type=Path,required=True);p.add_argument("--centroid",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--parallel",type=Path,required=True);a=p.parse_args();main(a.data,a.baseline,a.centroid,a.parallel,a.output)
