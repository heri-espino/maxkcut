"""Reproduce Table 2 visualizations from the frozen six-method terminal archive."""
from pathlib import Path
import csv, hashlib, json
from itertools import combinations
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.ticker import MaxNLocator
from PIL import Image
from plot_evaluation_dashboards import ROOT, LABELS, METHODS, COLORS

OUT = ROOT / "figures"
GEN = ROOT / "generated"
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load():
    archive=GEN/"evaluations-curves.npz"
    pairs=GEN/"six-pairs.csv"
    receipt=json.loads((GEN/"evaluation-dashboard-provenance.json").read_text())
    assert digest(archive)==receipt["source_npz_sha256"]
    with np.load(archive,allow_pickle=False) as z:
        assert tuple(z["methods"])==METHODS and len(z["graphs"])==71
        q=z["graphmean"][:,:,-1].T.copy()
        graphs=z["graphs"].copy()
        np.testing.assert_allclose(q.mean(0),z["mean"][:,-1],rtol=0,atol=1e-10)
    assert q.shape==(71,6) and np.isfinite(q).all()
    with pairs.open(newline="") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==15
    matrix=np.zeros((6,6))
    for (i,j),r in zip(combinations(range(6),2),rows):
        assert (r["A"],r["B"])==(LABELS[i],LABELS[j])
        d=q[:,j]-q[:,i]
        np.testing.assert_allclose(d.mean(),float(r["B_minus_A_pp"]),rtol=0,atol=1e-10)
        assert (int((d>1e-9).sum()),int((abs(d)<=1e-9).sum()),int((d< -1e-9).sum()))==tuple(int(r[k]) for k in ("B_wins","ties","B_losses"))
        matrix[i,j]=d.mean()
        matrix[j,i]=-d.mean()
    return q,graphs,matrix

def save(fig,stem):
    fig.savefig(OUT/(stem+".pdf"),bbox_inches="tight",pad_inches=.07)
    fig.savefig(OUT/(stem+".png"),dpi=200,bbox_inches="tight",pad_inches=.07)
    plt.close(fig)

def heatmap(matrix):
    fig,ax=plt.subplots(figsize=(6.2,4.7),layout="constrained")
    limit=float(np.max(np.abs(matrix)))
    norm=TwoSlopeNorm(vmin=-limit,vcenter=0,vmax=limit)
    cmap=plt.get_cmap("RdBu").copy()
    cmap.set_bad((1,1,1,0))
    # Complete antisymmetric matrix, including its zero diagonal.
    assert matrix.shape==(6,6) and np.isfinite(matrix).all()
    np.testing.assert_allclose(matrix,-matrix.T,atol=1e-12)
    np.testing.assert_array_equal(np.diag(matrix),np.zeros(6))
    im=ax.imshow(matrix,cmap=cmap,norm=norm)
    ax.set_xticks(range(6),LABELS,rotation=30,ha="right",rotation_mode="anchor",fontsize=14)
    ax.set_yticks(range(6),LABELS,fontsize=14)
    ax.set_xlabel("Method B (column)",fontsize=13)
    ax.set_ylabel("Method A (row)",fontsize=13)
    ax.set_xticks(np.arange(-.5,6,1),minor=True)
    ax.set_yticks(np.arange(-.5,6,1),minor=True)
    ax.grid(which="minor",color="white",linewidth=1.2)
    ax.tick_params(which="both",length=0)
    for spine in ax.spines.values():spine.set_visible(False)
    for i in range(6):
        for j in range(6):
            val=matrix[i,j]
            rgb=cmap(norm(val))[:3]
            luminance=.2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]
            ax.text(j,i,"0.000" if i==j else f"{val:+.3f}",ha="center",va="center",
                    fontsize=14,color="white" if luminance<.47 else "black")
    cb=fig.colorbar(im,ax=ax,shrink=.83,label="B − A (percentage points)")
    cb.ax.tick_params(labelsize=13)
    save(fig,"six-paired-terminal-heatmap")

def pairplot(q):
    # Full matrix: 30 ordered comparisons plus six marginal histograms.
    low=float(np.floor(q.min()/5)*5)
    high=float(np.ceil(q.max()/5)*5)
    if low==high: high=low+5
    bins=np.linspace(low,high,16)
    fig,axes=plt.subplots(6,6,figsize=(11.0,10.5))
    fig.subplots_adjust(left=.105,right=.985,bottom=.095,top=.94,wspace=.13,hspace=.13)
    counts=[]
    for i in range(6):
        for j in range(6):
            ax=axes[i,j]
            if i==j:
                ax.hist(q[:,i],bins=bins,color=COLORS[i],edgecolor="white",linewidth=.4)
                ax.set_xlim(low,high)
                ax.set_yticks([])
                ax.text(.96,.92,"n = 71",transform=ax.transAxes,ha="right",va="top",fontsize=11)
            else:
                d=q[:,i]-q[:,j]
                ax.plot([low,high],[low,high],color=".40",ls="--",lw=.85,zorder=1)
                # Each graph has the same winner hue in both mirrored panels.
                # The row method wins above equality; column method wins below.
                masks=(d< -1e-9,abs(d)<=1e-9,d>1e-9)
                for mask,color in zip(masks,(COLORS[j],"#777777",COLORS[i])):
                    ax.scatter(q[mask,j],q[mask,i],s=19,color=color,alpha=.9,
                               edgecolors="white",linewidths=.2,zorder=2,rasterized=True)
                ax.set(xlim=(low,high),ylim=(low,high),aspect="equal")
                w,t,l=(int(masks[2].sum()),int(masks[1].sum()),int(masks[0].sum()))
                counts.append((i,j,w,t,l))
                assert w+t+l==71
                ax.text(.04,.96,f"{w}/{t}/{l}",transform=ax.transAxes,ha="left",va="top",
                        fontsize=12,bbox=dict(facecolor="white",alpha=.88,edgecolor="none",pad=1.2))
                ax.yaxis.set_major_locator(MaxNLocator(3,integer=True))
            ax.xaxis.set_major_locator(MaxNLocator(3,integer=True))
            ax.tick_params(labelsize=11,length=2)
            if i==0: ax.set_title(LABELS[j],color=COLORS[j],fontsize=15,pad=5)
            if i!=5: ax.tick_params(labelbottom=False)
            else: ax.set_xlabel(LABELS[j],fontsize=14,color=COLORS[j])
            if j!=0: ax.tick_params(labelleft=False)
            else: ax.set_ylabel(LABELS[i],fontsize=14,color=COLORS[i])
    assert len(counts)==30
    cmap={(i,j):(w,t,l) for i,j,w,t,l in counts}
    for i,j,w,t,l in counts:
        assert cmap[j,i]==(l,t,w)
    fig.text(.545,.977,"Graphwise terminal reference quality (%) — 71 instances",ha="center",fontsize=15)
    fig.text(.545,.030,"Point color: winning method (diagonal histogram color); gray: ties. W/T/L: row relative to column.",ha="center",fontsize=12)
    # Fully rasterized, not just scatter artists. Lossless PNG is the actual
    # LaTeX asset; a raster-only PDF is supplied as a convenient standalone copy.
    stem=OUT/"six-terminal-pairplot"
    fig.savefig(stem.with_suffix(".png"),dpi=600,bbox_inches="tight",pad_inches=.07,facecolor="white")
    plt.close(fig)
    with Image.open(stem.with_suffix(".png")) as im:
        dimensions=list(im.size)
        im.convert("RGB").save(stem.with_suffix(".pdf"),"PDF",resolution=600,quality=98,subsampling=0)
    return dimensions

def main():
    q,graphs,matrix=load()
    plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":11,
                         "pdf.fonttype":42,"axes.spines.top":False,"axes.spines.right":False})
    heatmap(matrix);dimensions=pairplot(q)
    with (GEN/"six-terminal-graphwise.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["graph",*LABELS])
        w.writerows([g,*row] for g,row in zip(graphs,q))
    with (GEN/"six-terminal-heatmap.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["A(row)/B(column)",*LABELS])
        w.writerows([m,*row] for m,row in zip(LABELS,matrix))
    (GEN/"terminal-pairwise-provenance.json").write_text(json.dumps(
        dict(graphs=71,starts=30,methods=list(LABELS),pairs=15,
             source_npz_sha256=digest(GEN/"evaluations-curves.npz"),
             source_table_sha256=digest(GEN/"six-pairs.csv"),
             orientation="column minus row (pp)",heatmap_visible_cells=36,
             heatmap_mask="none",pairplot_panels=36,pairplot_scatter_panels=30,
             pairplot_histograms=6,pairplot_raster_dpi=600,pairplot_png_dimensions=dimensions,
             pairplot_png_sha256=digest(OUT/"six-terminal-pairplot.png"),
             winner_colors=dict(zip(LABELS,COLORS)),tie_color="#777777",
             table_means_and_wtl_verified=True,
             source_commit="f45e1d6837608b4fe2b319da007a452c3a9d2b38"),indent=2)+"\n")
    print("PASS: 71 graphs, 15 paired contrasts and W/T/L exactly reconcile with Table 2.")

if __name__=="__main__":
    main()
