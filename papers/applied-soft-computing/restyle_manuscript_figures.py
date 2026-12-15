"""Restyle the active manuscript from existing numeric archives only."""
from pathlib import Path
import csv, json, hashlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from plot_evaluation_dashboards import ROOT,LABELS,METHODS,COLORS,STYLES,main as evaluation_main
from paper_palette import AWESOMEFIGURES_COMMIT,HUES
from plot_terminal_pairwise import main as terminal_main
from median_dispersion import bands as empirical_bands, draw, legend_handles, export_npz, YLIM, LEVELS as MEDIAN_LEVELS, TAILS as MEDIAN_TAILS
from plot_evaluation_fan_options import bootstrap_weights, quantile_bands, figure, LEVELS as FAN_LEVELS
from plot_evaluation_dashboards import SELECTED_LEVELS

FIG=ROOT/"figures"
GEN=ROOT/"generated"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def other_clocks():
    plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":11,
                         "pdf.fonttype":42,"axes.spines.top":False,"axes.spines.right":False})
    for axis,label in (("wall","Elapsed search time (s)"),("cpu","Process CPU time (s)"),("rounds","Completed attempts or batches")):
        with np.load(GEN/(axis+"-curves.npz"),allow_pickle=False) as z:
            assert tuple(z["methods"])==METHODS and len(z["graphs"])==71
            x=z["grid"]/(1e9 if axis in ("wall","cpu") else 1)
            for stat,c,b in (("mean",z["mean"],z["mean_ci"]),("median",z["median"],z["iqr"])):
                if axis=="wall" and stat=="mean":
                    gm=z["graphmean"]
                    assert gm.shape==(6,71,len(x))
                    np.testing.assert_allclose(gm.mean(1),c,rtol=0,atol=1e-10)
                    weights=bootstrap_weights()
                    fan=np.array([quantile_bands(weights@v) for v in gm])
                    np.testing.assert_allclose(fan[:,-1],b,rtol=0,atol=1e-9)
                    np.savez_compressed(GEN/"wall-mean-bootstrap-fan.npz",grid_seconds=x,
                                        methods=METHODS,levels=FAN_LEVELS,mean=c,mean_bands=fan)
                    fig=figure(x,c,fan,"mean",SELECTED_LEVELS,elapsed=True)
                    for ext in ("pdf","png"):
                        fig.savefig(FIG/("six-wall-mean."+ext),dpi=600 if ext=="png" else 300,bbox_inches="tight",pad_inches=.06)
                    plt.close(fig)
                    continue
                fig,ax=plt.subplots(figsize=(7.2,4.0) if stat=="median" else (7.2,3.5),layout="constrained" if stat=="mean" else None)
                if stat=="median":
                    fig.subplots_adjust(left=.12,right=.98,top=.96,bottom=.20)
                    fan=empirical_bands(z["graphmedian"],c,b)
                    for i,name in enumerate(LABELS):
                        ax.step(x,c[i],where="post",color=COLORS[i],lw=1.5,label=name)
                        np.testing.assert_array_equal(ax.lines[-1].get_ydata(),c[i])
                    ax.set_ylim(*YLIM)
                    assert not ax.collections
                    export_npz(GEN/(axis+"-median-dispersion.npz"),x,c,fan)
                else:
                    for i,name in enumerate(LABELS):
                        ax.fill_between(x,b[i,0],b[i,1],step="post",color=COLORS[i],alpha=.10,linewidth=0)
                    for i,name in enumerate(LABELS):
                        ax.step(x,c[i],where="post",color=COLORS[i],lw=1.5,linestyle="-",marker=None,label=name)
                        np.testing.assert_array_equal(ax.lines[-1].get_ydata(),c[i])
                ax.set_xscale("symlog",linthresh=.001 if axis in ("wall","cpu") else 1)
                ax.set(xlim=(0,x[-1]),xlabel=label,ylabel=stat.capitalize()+" reference quality (%)")
                if stat=="median":
                    handles,labels=ax.get_legend_handles_labels()
                    fig.legend(handles,labels,ncol=6,loc="lower center",bbox_to_anchor=(.5,.025),frameon=False,fontsize=9)
                    assert ax.get_ylim()==YLIM
                else:
                    ax.legend(ncol=3,loc="lower right",frameon=False)
                ax.grid(False)
                for ext in ("pdf","png"):
                    fig.savefig(FIG/("six-"+axis+"-"+stat+"."+ext),dpi=600 if ext=="png" else 300,bbox_inches="tight",pad_inches=.06)
                plt.close(fig)
def extended():
    d=ROOT.parents[1]/"results/gset/experiment056-extreme-budget/interim-10m"
    with (d/"matched_curves.csv").open(newline="") as f: rows=list(csv.DictReader(f))
    with (d/"paired_differences.csv").open(newline="") as f: pair=list(csv.DictReader(f))
    fig,axs=plt.subplots(1,2,figsize=(7.2,3.2),layout="constrained")
    graphs=("G1","G11","G22","G32","G43","G48")
    for k in (0,4,5):
        z=[r for r in rows if r["stat"]=="mean" and r["method"]==METHODS[k] and float(r["budget"])>0]
        x=np.array([float(r["budget"]) for r in z]);y=np.array([float(r["center"]) for r in z])
        assert len(x)>0 and x[-1]==10_000_000
        axs[0].step(x,y,where="post",color=COLORS[k],linestyle="-",marker=None,label=LABELS[k])
    axs[0].set(xscale="log",xlabel="Directions",ylabel="Mean quality (%)");axs[0].legend(fontsize=8)
    for i,k in enumerate((4,5)):
        z=[r for r in pair if r["method"]==METHODS[k]]
        assert [(r["graph"],int(r["start"])) for r in z]==[(g,s) for g in graphs for s in range(1,4)]
        axs[1].scatter(np.arange(18)+(i-.5)*.22,[float(r["difference_pp"]) for r in z],s=12,color=COLORS[k],label=LABELS[k])
    axs[1].axhline(0,color=".5",lw=.8,ls="-");axs[1].set(xticks=[1,4,7,10,13,16],xticklabels=graphs,xlabel="Graph (three starts each)",ylabel="Gain vs GW (pp)")
    axs[1].legend(fontsize=8)
    # Style-specific paper asset: preserve the original numerical report figure and other manuscript copies.
    fig.savefig(FIG/"e056-interim-10m-paper-palette.pdf")
    fig.savefig(FIG/"e056-interim-10m-paper-palette.png",dpi=600)
    plt.close(fig)
def main():
    sources=[GEN/(a+"-curves.npz") for a in ("evaluations","wall","cpu","rounds")]
    sources+=[FIG/"fan-chart-options"/"fan-bands.npz",GEN/"six-pairs.csv"]
    d=ROOT.parents[1]/"results/gset/experiment056-extreme-budget/interim-10m"
    sources += [d/"matched_curves.csv",d/"paired_differences.csv"]
    hashes={str(p.relative_to(ROOT.parents[1])):sha(p) for p in sources}
    evaluation_main(); other_clocks(); terminal_main(); extended()
    assert hashes=={str(p.relative_to(ROOT.parents[1])):sha(p) for p in sources}
    receipt=dict(awesomefigures_commit=AWESOMEFIGURES_COMMIT,hues=list(HUES),ratio=1.4,
                 start_luminance=.66,chroma=.35,alpha=.8,background="#ffffff",
                 preserve_apparent=True,colors=dict(zip(LABELS,COLORS)),linestyle="solid",markers=False,
                 source_hashes=hashes,median_levels=[],median_tail_probabilities=[],wall_mean_levels=list(SELECTED_LEVELS),wall_mean_layout="linear and positive-log",median_ylim=[84,100],heatmap="signed diverging scale",pairplot="winner colors, gray ties; 600 DPI")
    (GEN/"paper-palette-provenance.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("PASS: manuscript palette",receipt["colors"],"all numeric archives unchanged.")
if __name__=="__main__":main()
