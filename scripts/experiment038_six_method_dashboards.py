"""Report-only six-method E038 dashboards; read audited frozen PCAG15 paths."""
from __future__ import annotations
import argparse,csv,hashlib,json,math,platform
from pathlib import Path
from itertools import combinations
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pypdf import PdfWriter

METHODS=("gw","kmeansnm","random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96")
NAMES=("GW","KMeansNM","HS","CHS","HSParallel32","HSBatches96")
COLORS=("#4477AA","#AA3377","#228833","#CC6677","#AA8800","#66CCEE")
STYLES=("--",":","-","-.","--","-")
GRAPHS=tuple(f"G{i}" for i in (*range(1,68),70,72,77,81))
P=(5,10,20,50,100,150,200,250,300)
SOURCE_COMMIT="082aa6f7c0db6e09329ff7c4197918b9d9532ef3"
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":11,
 "axes.labelsize":11,"axes.titlesize":12,"legend.fontsize":9,"pdf.fonttype":42,
 "axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18,
 "figure.dpi":150,"savefig.bbox":"tight"})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf8"))
def csvread(p):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def write(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def dump(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n",encoding="utf8")
def checktext(p,d):
    raw=p.read_bytes();lf=raw.replace(b"\r\n",b"\n")
    assert d in {hashlib.sha256(x).hexdigest() for x in (raw,lf,lf.replace(b"\n",b"\r\n"))}
def load(src):
    cov=read(src/"coverage.json")
    assert cov["complete"] and set(cov["completed"])==set(GRAPHS) and set(cov["completed"].values())=={30}
    runs={};rows=[];provenance=[];maxround=0;maxtime=0.;minpos=float("inf")
    for g in GRAPHS:
        folder=src/"graphs"/g;m=read(folder/"manifest.json");ident=m["identity"]
        assert m["complete"] and m["completed_starts"]==30 and ident["graph"]==g
        assert ident["machine"].upper()=="PCAG103A-15" and ident["patience"]==300 and ident["cap"]==5000
        checktext(folder/"per_start_policy.csv",m["policy_sha256"])
        assert sha(folder/"trajectories.npz")==m["trajectory_sha256"]
        rr=csvread(folder/"per_start_policy.csv")
        lookup={(r["method"],int(r["start"]),int(r["patience"])):r for r in rr}
        assert len(lookup)==len(rr)==6*30*9
        starts={}
        with np.load(folder/"trajectories.npz",allow_pickle=False) as z:
            for k,method in enumerate(METHODS):
                for s in range(1,31):
                    key=f"{s:02d}_{method}_"
                    c,b,w,iv=(z[key+f] for f in ("cut","best","wall_ns","intervals"))
                    assert c.ndim==b.ndim==w.ndim==iv.ndim==1 and len(c)==len(b)==len(w)==len(iv)
                    assert np.isfinite(c).all() and np.all(np.diff(w)>=0) and w[0]==0
                    np.testing.assert_allclose(b,np.maximum.accumulate(c),rtol=0,atol=1e-8)
                    r=lookup[method,s,300];ref=float(r["reference"]);assert ref>0
                    assert starts.setdefault(s,float(c[0]))==c[0]
                    assert int(r["stop"])==len(c)-1 and float(r["initial"])==c[0]
                    t=w/1e9;q=100*b/ref
                    for pat in P:
                        a=lookup[method,s,pat];j=int(a["stop"])
                        assert 0<=j<len(c) and float(a["reference"])==ref
                        np.testing.assert_allclose([b[j],q[j],t[j],iv[:j+1].sum()],
                            [float(a["cut"]),float(a["quality"]),float(a["seconds"]),float(a["intervals"])],rtol=1e-10,atol=1e-8)
                    runs[g,k,s]=(q,t)
                    maxround=max(maxround,len(c)-1);maxtime=max(maxtime,t[-1])
                    if (t>0).any():minpos=min(minpos,t[t>0].min())
                    first=int(np.flatnonzero(b>c[0]+1e-8)[0]) if (b>c[0]+1e-8).any() else None
                    bestidx=int(np.flatnonzero(b>=b[-1]-1e-8)[0])
                    rows.append(dict(graph=g,method=method,start=s,reference=ref,initial_cut=float(c[0]),
                        final_cut=float(b[-1]),initial_quality=float(q[0]),quality=float(q[-1]),
                        improvement_pp=float(q[-1]-q[0]),attempts=len(c)-1,seconds=float(t[-1]),
                        time_to_best_s=float(t[bestidx]),first_improvement_s=None if first is None else float(t[first]),
                        intervals=int(iv.sum()),directions=int(r["directions"]),reason=r["reason"]))
        provenance.append(dict(graph=g,rank=ident["rank"],factor_sha256=ident["factor_sha256"],
            graph_sha256=ident["graph_sha256"],trajectory_sha256=m["trajectory_sha256"],
            policy_sha256=m["policy_sha256"],manifest_sha256=sha(folder/"manifest.json"),machine=ident["machine"],
            threads=ident["threads"],eva_converged=m["eva"]["converged"]))
    assert len(runs)==len(rows)==12780
    return runs,rows,provenance,maxround,maxtime,minpos

def weights(n,draws,seed):
    rng=np.random.default_rng(seed)
    return np.array([np.bincount(a,minlength=n) for a in rng.integers(n,size=(draws,n))],dtype=float)/n
def band(w,x):
    out=np.empty((2,x.shape[1]))
    for lo in range(0,x.shape[1],128):
        hi=min(lo+128,x.shape[1]);out[:,lo:hi]=np.quantile(w@x[:,lo:hi],[.025,.975],axis=0)
    return out
def evaluate(q,t,x,clock):
    idx=np.searchsorted(t,x,side="right")-1 if clock else np.minimum(x.astype(int),len(q)-1)
    idx[x==0]=0
    return q[idx]
def test():
    q=np.array([1.,2.,3.]);t=np.array([0.,.2,.4])
    np.testing.assert_array_equal(evaluate(q,t,np.array([0.,.1,.2,.3,.4,1.]),True),[1,1,2,2,3,3])
    np.testing.assert_array_equal(evaluate(q,t,np.arange(5),False),[1,2,3,3,3])
    np.testing.assert_allclose(weights(30,2000,3804).sum(axis=1),1)
    np.testing.assert_allclose(band(weights(2,100,3),np.ones((2,3))),1)
    print("PASS carry-forward, right-continuous time, shared initial and bootstrap",flush=True)
def figpage(out,fig,slug,pages=None):
    p=out/"figures"/(slug+".pdf");p.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(p);plt.close(fig)
    if pages is not None:pages.append(p)
    return p
def combine(out,pages,name):
    writer=PdfWriter()
    for p in pages:writer.append(str(p))
    with (out/name).open("wb") as f:writer.write(f)
    writer.close()
def line(ax,x,y,k,low=None,high=None):
    ax.step(x,y,where="post",color=COLORS[k],ls=STYLES[k],lw=1.45,label=NAMES[k])
    if low is not None:ax.fill_between(x,low,high,step="post",color=COLORS[k],alpha=.11,linewidth=0)
def curve_arrays(runs,x,clock):
    shape=(71,6,len(x));mu=np.empty(shape);md=np.empty(shape);ci=np.empty((2,*shape));iq=np.empty_like(ci)
    for i,g in enumerate(GRAPHS):
        w=weights(30,2000,38040+i)
        for k in range(6):
            q=np.stack([evaluate(*runs[g,k,s],x,clock) for s in range(1,31)])
            assert np.all(np.diff(q,axis=1)>=-1e-8)
            np.testing.assert_allclose(q[:,-1],[runs[g,k,s][0][-1] for s in range(1,31)])
            mu[i,k]=q.mean(axis=0);md[i,k]=np.median(q,axis=0)
            ci[:,i,k]=band(w,q);iq[:,i,k]=np.quantile(q,[.25,.75],axis=0)
        print("curves",("elapsed" if clock else "attempts"),g,flush=True)
    bw=weights(71,10000,3801)
    bm=mu.mean(axis=0);bd=np.median(md,axis=0)
    bc=np.stack([band(bw,mu[:,k]) for k in range(6)],axis=1)
    bi=np.quantile(md,[.25,.75],axis=0)
    return mu,md,ci,iq,bm,bd,bc,bi
def dashboards(out,x,clock,arrays,minpos):
    mu,md,ci,iq,bm,bd,bc,bi=arrays
    for stat,v,b,center,bb in (("mean",mu,ci,bm,bc),("median",md,iq,bd,bi)):
        folder=out/(("seconds-" if clock else "iterations-")+stat);folder.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(folder/"curves.npz",x=x,methods=METHODS,graphs=GRAPHS,graph_center=v,
            graph_lower=b[0],graph_upper=b[1],benchmark_center=center,benchmark_lower=bb[0],benchmark_upper=bb[1])
        write(folder/"benchmark.csv",[dict(method=m,x=float(xx),center=float(center[k,j]),
            low=float(bb[0,k,j]),high=float(bb[1,k,j])) for k,m in enumerate(METHODS) for j,xx in enumerate(x)])
        pages=[];xlabel="Elapsed search time (s)" if clock else "Post-initial attempts (batches for PHS)"
        desc="Mean | pointwise 95% paired graph-bootstrap CI" if stat=="mean" else "Median of graph medians | graph IQR"
        fig,axes=plt.subplots(2,1,figsize=(10,8),layout="constrained")
        for j,ax in enumerate(axes):
            for k in range(6):line(ax,x,center[k],k,bb[0,k],bb[1,k])
            ax.set(xlabel=xlabel,ylabel="Reference quality (%)",title=desc+(" | linear" if j==0 else " | symlog"))
            if j:ax.set_xscale("symlog",linthresh=minpos if clock else 1.)
            ax.legend(ncol=3,loc="lower right")
        fig.suptitle("Experiment038 | Six methods | 71 graphs x 30 starts")
        figpage(folder,fig,"benchmark",pages)
        for i in range(0,71,6):
            fig,axs=plt.subplots(3,2,figsize=(11,10),layout="constrained")
            for j,ax in enumerate(axs.flat):
                h=i+j
                if h>=71:ax.set_visible(False);continue
                for k in range(6):line(ax,x,v[h,k],k,b[0,h,k],b[1,h,k])
                ax.set(title=GRAPHS[h],xlabel=xlabel,ylabel="Reference quality (%)")
                ax.set_xscale("symlog",linthresh=minpos if clock else 1.)
            handles,labels=axs.flat[0].get_legend_handles_labels()
            fig.legend(handles,labels,loc="outside lower center",ncol=3)
            fig.suptitle(("Mean with pointwise 95% paired start-bootstrap CI" if stat=="mean" else "Median with within-graph IQR")+" | "+xlabel)
            figpage(folder,fig,f"graphs_{i//6+1:02d}",pages)
        combine(folder,pages,"Experiment038_"+folder.name.replace("-","_")+"_Six_Method_Dashboard.pdf")
def complementary(src,out,rows,runs):
    folder=out/"comparisons";folder.mkdir(parents=True,exist_ok=True);pages=[]
    write(folder/"per_start.csv",rows)
    lookup={(r["graph"],r["method"],r["start"]):r for r in rows}
    def arr(field):
        return np.array([[[lookup[g,m,s][field] for s in range(1,31)] for m in METHODS] for g in GRAPHS],dtype=float)
    q=arr("quality");cuts=arr("final_cut");t=arr("seconds");tb=arr("time_to_best_s");gain=arr("improvement_pp");attempts=arr("attempts")
    mu=q.mean(2);md=np.median(q,2);best=q.max(2);bw=weights(71,10000,3801)
    summary=[]
    for i,g in enumerate(GRAPHS):
        w=weights(30,2000,38040+i)
        for k,m in enumerate(METHODS):
            lo,hi=np.quantile(w@q[i,k],[.025,.975])
            summary.append(dict(graph=g,method=m,starts=30,reference=lookup[g,m,1]["reference"],
              mean_cut=float(cuts[i,k].mean()),median_cut=float(np.median(cuts[i,k])),best_cut=float(cuts[i,k].max()),
              mean_quality=float(mu[i,k]),median_quality=float(md[i,k]),best_quality=float(best[i,k]),
              ci_low=float(lo),ci_high=float(hi),q25=float(np.quantile(q[i,k],.25)),q75=float(np.quantile(q[i,k],.75)),
              mean_seconds=float(t[i,k].mean()),median_seconds=float(np.median(t[i,k])),
              median_time_to_best_s=float(np.median(tb[i,k])),mean_attempts=float(attempts[i,k].mean()),
              cap_count=sum(lookup[g,m,s]["reason"]=="cap" for s in range(1,31))))
    write(folder/"per_graph.csv",summary)
    # Cross-check terminal outcomes against the published source summary.
    srcrows={(r["graph"],r["method"]):r for r in csvread(src/"per_graph.csv")}
    assert len(srcrows)==426
    for r in summary:
        z=srcrows[r["graph"],r["method"]]
        np.testing.assert_allclose([r["mean_cut"],r["median_cut"],r["best_cut"],r["mean_quality"],r["median_seconds"],r["cap_count"]],
          [float(z[k]) for k in ("mean","median","best","mean_quality","median_seconds","cap_count")],rtol=1e-10,atol=1e-8)
    agg=[];fig,axs=plt.subplots(2,2,figsize=(11,8),layout="constrained")
    for j,(name,v) in enumerate((("Mean quality",mu),("Median quality",md),("Best-of-30 quality",best),("Mean gain from start",gain.mean(2)))):
        ax=axs.flat[j]
        centers=np.median(v,axis=0) if j==1 else v.mean(axis=0)
        if j==1:lo,hi=np.quantile(v,[.25,.75],axis=0)
        else:lo,hi=np.quantile(bw@v,[.025,.975],axis=0)
        ax.bar(NAMES,centers,color=COLORS);ax.errorbar(np.arange(6),centers,yerr=[np.maximum(0,centers-lo),np.maximum(0,hi-centers)],fmt="none",color="black",capsize=3)
        ax.tick_params(axis="x",rotation=30);ax.set_ylabel("Percentage points" if j==3 else "Reference quality (%)");ax.set_title(name+(" | IQR" if j==1 else " | 95% CI"))
        for k,m in enumerate(METHODS):agg.append(dict(metric=name,method=m,center=float(centers[k]),low=float(lo[k]),high=float(hi[k])))
    figpage(folder,fig,"terminal_summary",pages);write(folder/"benchmark_summary.csv",agg)
    for name,v in (("mean",mu),("median",md),("best_of_30",best)):
        for i in range(0,71,12):
            fig,ax=plt.subplots(figsize=(12,5),layout="constrained");a=v[i:i+12];x=np.arange(len(a))
            for k in range(6):ax.bar(x+(k-2.5)*.14,a[:,k],.14,color=COLORS[k],label=NAMES[k])
            ax.set(xticks=x,xticklabels=GRAPHS[i:i+12],ylabel="Reference quality (%)",title=name.replace("_"," ").title()+" | graphwise terminal cut")
            ax.legend(ncol=3);figpage(folder,fig,f"{name}_graphs_{i//12+1:02d}",pages)
        fig,axs=plt.subplots(6,6,figsize=(12,12),layout="constrained")
        for i in range(6):
            for j in range(6):
                ax=axs[i,j]
                if i<j:ax.set_visible(False);continue
                if i==j:ax.hist(v[:,i],bins=12,color=COLORS[i],alpha=.8)
                else:
                    a,b=v[:,j],v[:,i];lo=min(a.min(),b.min());hi=max(a.max(),b.max());ax.plot([lo,hi],[lo,hi],color="0.6",lw=.7);ax.scatter(a,b,s=11,color=COLORS[i],alpha=.7)
                if i==5:ax.set_xlabel(NAMES[j],fontsize=9)
                if j==0:ax.set_ylabel(NAMES[i],fontsize=9)
                ax.tick_params(labelsize=7)
        fig.suptitle(name.replace("_"," ").title()+" | paired graphwise quality (%)")
        figpage(folder,fig,"pairplot_"+name,pages)
    pairs=[];diff=np.zeros((6,6));wins=np.zeros((6,6))
    for i,j in combinations(range(6),2):
        d=q[:,i]-q[:,j];dg=d.mean(1);lo,hi=np.quantile(bw@dg,[.025,.975])
        diff[i,j]=dg.mean();diff[j,i]=-diff[i,j]
        wins[i,j]=np.sum(dg>1e-9);wins[j,i]=np.sum(dg< -1e-9)
        pairs.append(dict(method_a=METHODS[i],method_b=METHODS[j],mean_difference_pp=float(dg.mean()),
            ci_low=float(lo),ci_high=float(hi),graph_wins=int(wins[i,j]),graph_ties=int(71-wins[i,j]-wins[j,i]),graph_losses=int(wins[j,i]),
            paired_start_wins=int((d>1e-9).sum()),paired_start_ties=int((abs(d)<=1e-9).sum()),paired_start_losses=int((d< -1e-9).sum())))
    write(folder/"paired_comparisons.csv",pairs)
    fig,axes=plt.subplots(1,2,figsize=(12,6),layout="constrained")
    for ax,a,title,cmap,fmt in ((axes[0],diff,"Row - column | mean quality (pp)","RdBu_r",".2f"),(axes[1],wins,"Graph wins | row beats column","Blues",".0f")):
        vmax=max(abs(a).max(),1e-9);im=ax.imshow(a,cmap=cmap,vmin=-vmax if a is diff else 0,vmax=vmax)
        for i in range(6):
            for j in range(6):ax.text(j,i,format(a[i,j],fmt) if i!=j else "-",ha="center",va="center",fontsize=9,color="white" if abs(a[i,j])>.65*vmax else "black")
        ax.set(xticks=range(6),yticks=range(6),xticklabels=NAMES,yticklabels=NAMES,title=title);ax.tick_params(axis="x",rotation=45);fig.colorbar(im,ax=ax,shrink=.7)
    figpage(folder,fig,"paired_heatmaps",pages)
    fig,ax=plt.subplots(figsize=(9,7),layout="constrained")
    y=np.arange(len(pairs));v=np.array([r["mean_difference_pp"] for r in pairs])
    ax.errorbar(v,y,xerr=[np.maximum(0,v-np.array([r["ci_low"] for r in pairs])),np.maximum(0,np.array([r["ci_high"] for r in pairs])-v)],fmt="o",capsize=3)
    ax.axvline(0,color="0.5");ax.set(yticks=y,yticklabels=[NAMES[METHODS.index(r["method_a"])]+" - "+NAMES[METHODS.index(r["method_b"])] for r in pairs],xlabel="Mean paired difference (percentage points)",title="All 15 method pairs | 95% paired graph-bootstrap intervals");ax.invert_yaxis()
    figpage(folder,fig,"paired_forest",pages)
    fig,axs=plt.subplots(2,2,figsize=(11,8),layout="constrained")
    for k in range(6):
        for ax,v,lab in ((axs[0,0],q[:,k,:].ravel(),"Reference quality (%)"),(axs[0,1],gain[:,k,:].ravel(),"Gain from common initial cut (pp)"),(axs[1,0],t[:,k,:].ravel(),"Complete elapsed search (s)"),(axs[1,1],tb[:,k,:].ravel(),"Time to best observed cut (s)")):
            xx=np.sort(v);ax.step(xx,np.arange(1,len(xx)+1)/len(xx),where="post",color=COLORS[k],label=NAMES[k]);ax.set(xlabel=lab,ylabel="Empirical CDF")
    for ax in axs[1]:ax.set_xscale("symlog",linthresh=1e-5)
    axs[0,0].legend(ncol=2);figpage(folder,fig,"distributions",pages)
    fig,axs=plt.subplots(1,2,figsize=(11,5),layout="constrained")
    for k in range(6):
        axs[0].scatter(np.median(t[:,k],axis=1),mu[:,k],color=COLORS[k],s=15,alpha=.55,label=NAMES[k])
        axs[1].scatter(np.median(t[:,k],axis=1),gain[:,k].mean(1),color=COLORS[k],s=15,alpha=.55,label=NAMES[k])
    for ax,lab in zip(axs,("Mean reference quality (%)","Mean gain (pp)")):ax.set(xscale="log",xlabel="Graph median elapsed search (s)",ylabel=lab)
    axs[0].legend(ncol=2);figpage(folder,fig,"quality_time_scatter",pages)
    # Patience sensitivity from the same 300-patience trajectories, not new trials.
    pr=csvread(src/"per_start_policy.csv");assert len(pr)==12780*9
    pmap={(r["graph"],r["method"],int(r["start"]),int(r["patience"])):r for r in pr};assert len(pmap)==len(pr)
    sensitivity=[];fig,axs=plt.subplots(2,2,figsize=(11,8),layout="constrained")
    for k,m in enumerate(METHODS):
        for pat in P:
            z=np.array([[float(pmap[g,m,s,pat]["quality"]) for s in range(1,31)] for g in GRAPHS])
            sec=np.array([[float(pmap[g,m,s,pat]["seconds"]) for s in range(1,31)] for g in GRAPHS])
            st=np.array([[float(pmap[g,m,s,pat]["stop"]) for s in range(1,31)] for g in GRAPHS])
            ci=np.quantile(bw@z.mean(1),[.025,.975])
            sensitivity.append(dict(method=m,patience=pat,mean_quality=float(z.mean()),median_quality=float(np.median(np.median(z,axis=1))),ci_low=float(ci[0]),ci_high=float(ci[1]),mean_seconds=float(sec.mean()),mean_attempts=float(st.mean())))
        a=[r for r in sensitivity if r["method"]==m]
        for ax,field,lab in zip(axs.flat,("mean_quality","median_quality","mean_seconds","mean_attempts"),("Mean quality (%)","Median quality (%)","Mean elapsed seconds","Mean attempts")):
            ax.plot(P,[r[field] for r in a],color=COLORS[k],label=NAMES[k]);ax.set(xlabel="Patience (attempts / batches)",ylabel=lab,xscale="log")
    axs[0,0].legend(ncol=2);figpage(folder,fig,"patience_sensitivity",pages);write(folder/"patience_summary.csv",sensitivity)
    combine(folder,pages,"Experiment038_Six_Method_Comparisons.pdf")

def main(src,out):
    test();out.mkdir(parents=True,exist_ok=True)
    runs,rows,prov,horizon,maxt,minpos=load(src)
    write(out/"source_provenance.csv",prov)
    x=np.arange(horizon+1)
    timegrid=np.unique(np.r_[0.,np.geomspace(minpos,maxt,350),np.linspace(0,maxt,151),maxt])
    for grid,clock in ((x,False),(timegrid,True)):
        arrays=curve_arrays(runs,grid,clock);dashboards(out,grid,clock,arrays,minpos)
    complementary(src,out,rows,runs)
    dump(out/"manifest.json",dict(complete=True,source_commit=SOURCE_COMMIT,source_run=48917387138,
        trajectories=len(rows),graphs=71,methods=list(METHODS),starts=30,patience=300,
        attempt_horizon=horizon,elapsed_horizon_s=maxt,elapsed_grid_points=len(timegrid),
        graph_bootstrap=10000,start_bootstrap=2000,clock="recorded cumulative perf_counter_ns",
        timing_scope="post-initial search only, includes batch completion, excludes warmup, EVA and external audit",
        source_coverage_sha256=sha(src/"coverage.json"),script_sha256=sha(Path(__file__)),
        python=platform.python_version(),numpy=np.__version__,matplotlib=matplotlib.__version__))
    print("PASS six-method dashboard build; all 12780 audited compact trajectories reconciled",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--test",action="store_true");p.add_argument("--source",type=Path);p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.test:test()
    else:main(a.source,a.output)
