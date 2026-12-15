"""Harmonize E058 manuscript reporting with G-set from frozen archives only."""
from pathlib import Path
from itertools import combinations
import csv,json,hashlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from paper_palette import COLORS
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parents[1]/"results/snap/experiment058-rank100"
DASH=SRC/"dashboard";GEN=ROOT/"generated";FIG=ROOT/"figures"
RAW=SRC/"run-49432165957-1/e058-receipts-1/six-method-pilot/manifest.json"
REF=ROOT/"supplementary/snap-eva-table3-reference.csv"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def csvread(p):
    with p.open(newline="") as f:return list(csv.DictReader(f))
def tab(name,align,head,rows):
    lines=[r"\begin{tabular}{"+align+"}",r"\toprule"," & ".join(head)+r"\\",r"\midrule"]
    lines+=[" & ".join(map(str,row))+r"\\" for row in rows]
    lines += [r"\bottomrule",r"\end{tabular}"]
    (GEN/(name+".tex")).write_text("\n".join(lines)+"\n")
m=read(RAW);d=read(DASH/"manifest.json")
assert d["source_manifest_sha256"]==sha(RAW) and d["pdf_sha256"]==sha(DASH/"dashboard.pdf")
assert len(m["records"])==90 and not m["failures"] and d["starts"]==1
methods=d["methods"];names=["GW","KMeansNM","HS","CHS","PHS32","PHS96"]
rows=m["records"];graphs=list(dict.fromkeys(r["graph"] for r in rows));lookup={(r["graph"],r["method"]):r for r in rows}
assert len(graphs)==15 and len(lookup)==90
good=[g for g in graphs if lookup[g,methods[0]]["reference"] is not None]
assert len(good)==14 and set(graphs)-set(good)=={"adaptive"}
refs={r["graph"]:r for r in csvread(REF)}
assert set(refs)==set(graphs)
cuts=np.array([[lookup[g,k]["best_cut"] for k in methods] for g in graphs])
q=np.array([[100*lookup[g,k]["best_cut"]/lookup[g,k]["reference"] for k in methods] for g in good])
fmt=lambda x:f"{int(x):,}"
tex=lambda s:s.replace("_",r"\_")
reference_rows=[]
for i,g in enumerate(graphs):
    r=refs[g];ref=lookup[g,methods[0]]["reference"]
    if g in good:
        assert r["status"]=="verified" and int(r["reference"])==ref
        assert max(int(r["eva_p"+str(p)]) for p in (25,50,100))==ref==int(r["eva_p"+r["reference_rank"]])
        rank=r["reference_rank"];rs=fmt(ref);gain=f"{100*(cuts[i].max()/ref-1):.3f}"
    else:
        assert not r["reference"] and ref is None
        rank=rs=gain="--"
    win="/".join(names[j] for j in np.flatnonzero(cuts[i]==cuts[i].max()))
    if len(win)>32:win="All six"
    reference_rows.append([tex(g),rank,rs,fmt(cuts[i].max()),win,gain])
tab("snap-eva-reference","lrrrrl",["Graph","Pub. rank","Pub. cut","Our best","Method",r"Gain (\%)"],reference_rows)
pairs={(r["method_a"],r["method_b"]):r for r in csvread(DASH/"paired_comparisons.csv")}
out=[]
for i,j in combinations(range(6),2):
    p=pairs[methods[j],methods[i]]
    delta=float(p["mean_difference_pp"])
    np.testing.assert_allclose(delta,(q[:,j]-q[:,i]).mean(),rtol=0,atol=1e-9)
    assert [int(p[k]) for k in ("wins","ties","losses")]==[int((cuts[:,j]>cuts[:,i]).sum()),int((cuts[:,j]==cuts[:,i]).sum()),int((cuts[:,j]<cuts[:,i]).sum())]
    out.append([names[i],names[j],f"{delta:+.3f}",f'[{float(p["ci_low"]):+.3f}, {float(p["ci_high"]):+.3f}]',"/".join(p[k] for k in ("wins","ties","losses"))])
tab("snap-pairs","llrrr",["Method A","Method B","B minus A",r"95\% CI","W/T/L"],out)
resources=[]
for k,name in zip(methods,names):
    a=[lookup[g,k] for g in graphs]
    v=[np.median([r[f] for r in a]) for f in ("rounds","directions","wall_seconds","cpu_seconds")]
    resources.append([name,f"{v[0]:.1f}",f"{v[1]:.1f}",f"{v[2]:.6f}",f"{v[3]:.6f}"])
tab("snap-resources","lrrrr",["Method","Rounds","Evaluations","Wall","CPU"],resources)
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":11,
 "axes.labelsize":11,"axes.titlesize":11.5,"legend.fontsize":10,"pdf.fonttype":42,
 "axes.spines.top":False,"axes.spines.right":False})
levels=np.array([25,50,75,95])
axes_def=[("directions","evaluations","Completed directions or Lloyd assignments",[1,10,32,96,100,300,1000]),
          ("wall_ns","wall","Elapsed search time (s)",[.001,.01,.1,1,10,100,1000]),
          ("cpu_ns","cpu","Process CPU time (s)",[.01,.1,1,10,100,1000])]
budget_rows=[];provenance={}
for file_axis,axis,label,budgets in axes_def:
    p=DASH/("benchmark_"+file_axis+".npz")
    with np.load(p,allow_pickle=False) as z:
        x=z["x"];a=z["quality"];mean=z["mean"];median=z["median"];bands=z["mean_bands"]
        assert list(z["methods"])==methods and list(z["graphs"])==good and np.array_equal(z["levels"],levels)
        np.testing.assert_allclose(a.mean(0),mean,rtol=0,atol=1e-10)
        np.testing.assert_allclose(np.median(a,axis=0),median,rtol=0,atol=1e-10)
        np.testing.assert_allclose(a[:,:,-1],q,rtol=0,atol=1e-10)
        assert x[0]==0 and np.all(np.diff(x)>0)
        for budget in budgets:
            if budget>x[-1]:continue
            v=mean[:,np.searchsorted(x,budget,side="right")-1]
            budget_rows.append([axis,f"{budget:g}",*[f"{n:.3f}" for n in v]])
        provenance[axis]={"source_sha256":sha(p),"horizon":float(x[-1]),"points":len(x),"budget_values":[b for b in budgets if b<=x[-1]]}
        if axis=="cpu":continue
        for stat,center in [("mean",mean),("median",median)]:
            fig,axs=plt.subplots(1,2,figsize=(9.4,4.25),sharey=True)
            fig.subplots_adjust(left=.09,right=.985,top=.87,bottom=.29 if stat=="mean" else .22,wspace=.12)
            fig.suptitle("Mean: pointwise bootstrap intervals | 25/50/75/95%" if stat=="mean" else "Median incumbent quality",fontsize=12,y=.98)
            for j,ax in enumerate(axs):
                keep=x>0 if j else np.ones(len(x),bool)
                xx=x[keep]
                if stat=="mean":
                    for k,color in enumerate(COLORS):
                        for lev,alpha in [(3,.055),(2,.11),(1,.18)]:
                            b=bands[k];ax.fill_between(xx,b[lev,0,keep],b[lev-1,0,keep],step="post",color=color,alpha=alpha,linewidth=0)
                            ax.fill_between(xx,b[lev-1,1,keep],b[lev,1,keep],step="post",color=color,alpha=alpha,linewidth=0)
                        ax.fill_between(xx,bands[k,0,0,keep],bands[k,0,1,keep],step="post",color=color,alpha=.28,linewidth=0)
                for k,name in enumerate(names):
                    ax.step(xx,center[k,keep],where="post",color=COLORS[k],lw=1.45,label=name)
                    np.testing.assert_array_equal(ax.lines[-1].get_ydata(),center[k,keep])
                ax.set_xscale("log" if j else "linear");ax.set_xlim(xx[0],xx[-1])
                ax.set_title("(b) Semi-logarithmic scale" if j else "(a) Linear scale")
                ax.grid(False)
                if stat=="median":assert not ax.collections
            axs[0].set_ylabel(stat.capitalize()+" reference quality (%)")
            fig.supxlabel(label,y=.195 if stat=="mean" else .135,fontsize=11)
            fig.legend(handles=[Line2D([0],[0],color=c,label=n) for c,n in zip(COLORS,names)],loc="lower center",bbox_to_anchor=(.5,.092 if stat=="mean" else .025),ncol=6,frameon=False)
            if stat=="mean":
                fig.legend(handles=[Patch(facecolor=".25",alpha=a,label=f"{l}%") for l,a in zip(levels,[.28,.18,.11,.055])],title="Central band coverage",loc="lower center",bbox_to_anchor=(.5,.005),ncol=4,frameon=False,fontsize=9,title_fontsize=9)
            for ext in ("pdf","png"):
                fig.savefig(FIG/(f"snap-{axis}-{stat}.{ext}"),dpi=300 if ext=="png" else 150,bbox_inches="tight",pad_inches=.06)
            plt.close(fig)
tab("snap-budgets","llrrrrrr",["Axis","Budget",*names],budget_rows)
(GEN/"snap-harmonized-provenance.json").write_text(json.dumps({"source_run":49432165957,"graphs":15,"reference_graphs":14,"starts":1,
    "source_manifest_sha256":sha(RAW),"table3_doi":"10.1016/j.rico.2026.100759","reference_csv_sha256":sha(REF),"mean_levels":levels.tolist(),
    "median_levels":[],"axes":provenance,"published_maxima_verified":14,"no_numerical_rerun":True},indent=2)+"\n")
print("PASS harmonized SNAP: 14 Table 3 denominators, 15 paired contrasts, common-budget and resource tables, four exact convergence figures.")
