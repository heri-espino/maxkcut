"""Three fan-chart alternatives from the frozen 71-graph evaluation archive.

Mean: same paired graph-bootstrap replicates as the manuscript.
Median: empirical central dispersion of graphwise medians, not confidence.
No new optimization, no manuscript modifications, no interpolation.
"""
from pathlib import Path
import csv, json, hashlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
from matplotlib.patches import Patch
from matplotlib.backends.backend_pdf import PdfPages
from plot_evaluation_dashboards import ROOT, LABELS, METHODS, COLORS, STYLES, HORIZON

OUT=ROOT/"figures"/"fan-chart-options"
VARIANTS={"A-50-95":(50,95), "B-50-80-95":(50,80,95), "C-25-50-75-95":(25,50,75,95)}
LEVELS=np.array([25,50,75,80,95])
ALPHAS={2:(.065,.22),3:(.065,.14,.25),4:(.055,.11,.18,.28)}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def bootstrap_weights():
    state=3801
    weights=np.zeros((10000,71),dtype=np.float64)
    for b in range(len(weights)):
        for _ in range(71):
            state=(1664525*state+1013904223)%2**32
            weights[b,(state*71)//2**32]+=1/71
    np.testing.assert_allclose(weights.sum(1),1,rtol=0,atol=1e-14)
    return weights

def quantile_bands(values):
    # shape of values: replicate x coordinate; result: level x bound x coordinate
    probs=np.column_stack(((1-LEVELS/100)/2,(1+LEVELS/100)/2))
    return np.quantile(values,probs.ravel(),axis=0).reshape(len(LEVELS),2,-1)

def bands_for(graphmean, graphmed):
    w=bootstrap_weights()
    mb=np.array([quantile_bands(w@v) for v in graphmean])
    db=np.array([quantile_bands(v) for v in graphmed])
    for b in (mb,db):
        assert np.isfinite(b).all()
        assert (b[:,:,0]<=b[:,:,1]).all()
        assert (np.diff(b[:,:,0],axis=1)<=1e-10).all()
        assert (np.diff(b[:,:,1],axis=1)>=-1e-10).all()
    return mb,db

def figure(x,center,bands,stat,levels, *, elapsed=False):
    # All versions use the same y limits based on the outermost 95% band.
    idx=[int(np.flatnonzero(LEVELS==c)[0]) for c in levels]
    outer=bands[:,-1]
    ymin=min(float(outer.min()),float(center.min()))
    ymax=max(float(outer.max()),float(center.max()))
    pad=.025*(ymax-ymin)
    alphas=ALPHAS[len(levels)]
    with plt.rc_context({"font.family":"STIXGeneral","mathtext.fontset":"stix",
          "font.size":11,"axes.labelsize":11,"axes.titlesize":11.5,
          "legend.fontsize":10,"pdf.fonttype":42,
          "axes.spines.top":False,"axes.spines.right":False}):
        fig,axes=plt.subplots(1,2,figsize=(9.4,4.25),sharey=True)
        fig.subplots_adjust(left=.085,right=.984,top=.875,bottom=.29,wspace=.10)
        fig.suptitle(("Mean: pointwise bootstrap intervals" if stat=="mean"
                     else "Median: central empirical dispersion")+
                     " | "+"/".join(map(str,levels))+"%",fontsize=12,y=.98)
        for ax,log in zip(axes,(False,True)):
            keep=x>0 if log else np.ones(len(x),dtype=bool)
            xx=x[keep]
            # Disjoint rings rather than cumulative alpha: each color has a
            # well-defined opacity, with darkest central region. All bands
            # drawn before any center lines, so no method's line is obscured.
            for j in range(len(idx)-1,0,-1):
                o,n=idx[j],idx[j-1]
                alpha=alphas[len(idx)-1-j]
                for i in range(6):
                    b=bands[i]
                    ax.fill_between(xx,b[o,0,keep],b[n,0,keep],step="post",
                                    color=COLORS[i],alpha=alpha,linewidth=0)
                    ax.fill_between(xx,b[n,1,keep],b[o,1,keep],step="post",
                                    color=COLORS[i],alpha=alpha,linewidth=0)
            for i in range(6):
                ax.fill_between(xx,bands[i,idx[0],0,keep],bands[i,idx[0],1,keep],
                                step="post",color=COLORS[i],alpha=alphas[-1],linewidth=0)
            for i,name in enumerate(LABELS):
                ax.step(xx,center[i,keep],where="post",color=COLORS[i],
                        lw=1.45,linestyle=STYLES[i],marker=None,label=name)
                np.testing.assert_array_equal(ax.lines[-1].get_ydata(),center[i,keep])
            ax.set_xscale("log" if log else "linear")
            if elapsed:
                from matplotlib.ticker import LogLocator, MaxNLocator, LogFormatterMathtext
                ax.set_xlim(x[x>0][0] if log else 0,x[-1])
                if log:
                    ax.xaxis.set_major_locator(LogLocator(base=10,numticks=7))
                    ax.xaxis.set_major_formatter(LogFormatterMathtext())
                    ax.xaxis.set_minor_locator(NullLocator())
                else:
                    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
            else:
                ax.set_xlim(1 if log else 0,HORIZON)
                ticks=[1,10,100,1000,10000,100000] if log else list(range(0,100001,20000))
                ax.xaxis.set_major_locator(FixedLocator(ticks))
                ax.xaxis.set_major_formatter(FuncFormatter(lambda n,_:f"{n:,.0f}"))
                ax.xaxis.set_minor_locator(NullLocator())
            ax.tick_params(axis="x",labelsize=10)
            ax.set_title("(b) Semi-logarithmic scale" if log else "(a) Linear scale",pad=7)
            ax.set_ylim(ymin-pad,ymax+pad);ax.grid(False)
        axes[0].set_ylabel(stat.capitalize()+" reference quality (%)")
        assert axes[0].get_ylim()==axes[1].get_ylim()
        if elapsed:
            assert axes[0].get_xlim()==(0,x[-1]) and axes[1].get_xlim()==(x[x>0][0],x[-1])
        else:
            assert axes[0].get_xlim()==(0,HORIZON) and axes[1].get_xlim()==(1,HORIZON)
        fig.supxlabel("Elapsed search time (s)" if elapsed else "Completed directions or Lloyd assignments",y=.195,fontsize=11)
        handles,labels=axes[0].get_legend_handles_labels()
        fig.legend(handles,labels,loc="lower center",bbox_to_anchor=(.5,.092),
                   ncol=6,frameon=False,columnspacing=1.15,handlelength=2.6)
        # Neutral swatches explain opacity; actual band hue matches each method.
        patches=[Patch(facecolor="#333333",alpha=a,label=f"{c}%") for c,a in zip(reversed(levels),alphas)]
        fig.legend(handles=patches,loc="lower center",bbox_to_anchor=(.5,.015),
                   ncol=len(levels),frameon=False,title="Central band coverage",title_fontsize=9)
    return fig

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    src=ROOT/"generated"/"evaluations-curves.npz"
    prov=json.loads((ROOT/"generated"/"evaluation-dashboard-provenance.json").read_text())
    assert sha(src)==prov["source_npz_sha256"]
    assert prov["trajectories"]==12780 and prov["graphs"]==71
    with np.load(src,allow_pickle=False) as z:
        assert tuple(z["methods"])==METHODS and len(z["graphs"])==71
        x=z["grid"];gmean=z["graphmean"];gmed=z["graphmedian"]
        mean=z["mean"];median=z["median"]
        assert gmean.shape==gmed.shape==(6,71,len(x))
        np.testing.assert_allclose(gmean.mean(1),mean,rtol=0,atol=1e-10)
        np.testing.assert_allclose(np.median(gmed,axis=1),median,rtol=0,atol=1e-10)
        mb,db=bands_for(gmean,gmed)
        # Mandatory reconciliation against the actual manuscript's intervals.
        np.testing.assert_allclose(mb[:,-1],z["mean_ci"],rtol=0,atol=1e-9)
        np.testing.assert_allclose(db[:,1],z["iqr"],rtol=0,atol=1e-9)
        assert x[0]==0 and 1 in x and HORIZON in x and np.all(np.diff(x)>0)
        mask=x<=HORIZON
        x=x[mask];mean=mean[:,mask];median=median[:,mask]
        mb=mb[:,:,:,mask];db=db[:,:,:,mask]
    np.savez_compressed(OUT/"fan-bands.npz",grid=x,levels=LEVELS,methods=METHODS,
                        mean=mean,median=median,mean_bands=mb,median_bands=db)
    with (OUT/"fan-bands.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.writer(f);w.writerow(["budget","method","statistic","central_level","center","lower","upper"])
        for stat,c,b in (("mean",mean,mb),("median",median,db)):
            for i,m in enumerate(METHODS):
                for j,l in enumerate(LEVELS):
                    w.writerows((int(t),m,stat,int(l),c[i,k],b[i,j,0,k],b[i,j,1,k]) for k,t in enumerate(x))
    with PdfPages(OUT/"Fan_Chart_Options.pdf") as pdf:
        for name,levels in VARIANTS.items():
            for stat,c,b in (("mean",mean,mb),("median",median,db)):
                fig=figure(x,c,b,stat,levels)
                stem=f"{name}-{stat}"
                fig.savefig(OUT/(stem+".pdf"),bbox_inches="tight",pad_inches=.06)
                fig.savefig(OUT/(stem+".png"),dpi=180,bbox_inches="tight",pad_inches=.06)
                pdf.savefig(fig,bbox_inches="tight",pad_inches=.06);plt.close(fig)
    receipt=dict(source_npz_sha256=sha(src),graphs=71,starts_per_graph=30,trajectories=12780,
                 source_commit="da6aa863317851626fe3bff311eeb6783db4ee93",
                 mean="pointwise percentile intervals of paired graph-bootstrap means; 10000 replicates; original LCG seed 3801",
                 median="empirical equal-tail quantiles of 71 graphwise medians; not confidence intervals",
                 variants=VARIANTS,levels=LEVELS.tolist(),horizon=HORIZON,
                 linear=[0,HORIZON],log=[1,HORIZON],mean_95_reconciled=True,median_50_reconciled=True,
                 numpy=np.__version__,matplotlib=matplotlib.__version__)
    (OUT/"provenance.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("PASS: exact original 95% mean and 50% median bands; six fan dashboards; no reruns.")
if __name__=="__main__":
    main()
