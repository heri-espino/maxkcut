"""Experiment059: paired graph-level exact signed-rank comparisons."""
from pathlib import Path
from itertools import combinations
import csv,json,hashlib
import numpy as np
from scipy.stats import rankdata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"papers/applied-soft-computing"; G=P/"generated"
S=ROOT/"results/snap/experiment058-rank100"
OUT=ROOT/"results/experiment059-wilcoxon"; OUT.mkdir(parents=True,exist_ok=True)
NAMES=["GW","KMeansNM","HS","CHS","PHS32","PHS96"]
METHODS=["gw","kmeansnm","random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96"]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def csvread(p):
    with p.open(newline="") as f:return list(csv.DictReader(f))
def test(d):
    d=np.round(np.asarray(d),10)
    wins=int((d>0).sum());losses=int((d<0).sum());ties=int((d==0).sum())
    d=d[d!=0]
    if not len(d):return 0.,0.,1.,0.,wins,ties,losses
    ranks=np.rint(2*rankdata(abs(d),method="average")).astype(int)
    total=int(ranks.sum());pos=int(ranks[d>0].sum())
    counts=[0]*(total+1);counts[0]=1
    for rank in ranks:
        rank=int(rank)
        for k in range(total,rank-1,-1):counts[k]+=counts[k-rank]
    assert sum(counts)==2**len(d)
    p=sum(v for k,v in enumerate(counts) if abs(2*k-total)>=abs(2*pos-total))/2**len(d)
    return pos/2,(total-pos)/2,p,(2*pos-total)/total,wins,ties,losses
assert test([1,2,3])[2]==.25 and test([0,0])[2]==1 and test([1,-1])[2]==1 and test([1,1,1])[2]==.25
gfile=G/"evaluations-curves.npz"
assert sha(gfile)==read(G/"evaluation-dashboard-provenance.json")["source_npz_sha256"]
with np.load(gfile,allow_pickle=False) as z:
    g=z["graphmean"][:,:,-1].T.copy(); graphs=list(z["graphs"])
assert g.shape==(71,6)
table=csvread(G/"six-terminal-graphwise.csv")
assert [r["graph"] for r in table]==graphs
np.testing.assert_allclose(g,[[float(r[k]) for k in NAMES] for r in table],atol=1e-9,rtol=0)
raw=S/"run-49432165957-1/e058-receipts-1/six-method-pilot/manifest.json"
m=read(raw);d=read(S/"dashboard/manifest.json")
assert sha(raw)==d["source_manifest_sha256"] and len(m["records"])==90 and not m["failures"]
lookup={(r["graph"],r["method"]):r for r in m["records"]}
assert len(lookup)==90 and all(r["start"]==0 and r["rank"]==100 for r in m["records"])
sg=list(dict.fromkeys(r["graph"] for r in m["records"] if r["reference"] is not None))
assert len(sg)==14
s=np.array([[100*lookup[g,k]["best_cut"]/lookup[g,k]["reference"] for k in METHODS] for g in sg])
allrows=[]
for cohort,q,gg in [("G-set",g,graphs),("SNAP",s,sg)]:
    rows=[]
    for i,j in combinations(range(6),2):
        delta=q[:,j]-q[:,i];wp,wm,p,e,w,t,l=test(delta)
        rows.append(dict(cohort=cohort,A=NAMES[i],B=NAMES[j],n=len(gg),nonzero=w+l,Wplus=wp,Wminus=wm,p_raw=p,rank_biserial=e,mean_difference_pp=float(delta.mean()),median_difference_pp=float(np.median(delta)),wins=w,ties=t,losses=l))
    running=0
    for rank,i in enumerate(sorted(range(15),key=lambda i:rows[i]["p_raw"])):
        running=max(running,min(1,(15-rank)*rows[i]["p_raw"]))
        rows[i]["p_holm"]=running;rows[i]["reject_0_05"]=running<=.05
    allrows+=rows
with (OUT/"pairwise.csv").open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
with (OUT/"graphwise.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(["cohort","graph",*NAMES])
    for cohort,q,gg in [("G-set",g,graphs),("SNAP",s,sg)]:
        for name,row in zip(gg,q):w.writerow([cohort,name,*row])
lines=[]
for cohort in ["G-set","SNAP"]:
    rr=[r for r in allrows if r["cohort"]==cohort]
    lines.append(f"{cohort}: {sum(r['reject_0_05'] for r in rr)} of 15 paired comparisons reject the null at Holm-adjusted 0.05.")
    for a,b in [("GW","PHS96"),("HS","CHS"),("PHS32","PHS96")]:
        r=next(x for x in rr if x["A"]==a and x["B"]==b);p=r["p_holm"]
        ptext=(r"\("+f"{p:.3e}".split("e")[0]+r"\times10^{"+str(int(f"{p:.3e}".split("e")[1]))+"}"+r"\)") if p<.001 else f"{p:.3f}"
        lines.append(f"{b} versus {a}: adjusted "+r"\(p\)="+ptext+f", rank-biserial effect {r['rank_biserial']:+.3f}.")
(G/"wilcoxon-summary.tex").write_text(" ".join(lines)+"\n")
palette=read(G/"paper-palette-provenance.json")["colors"]
plt.rcParams.update({"font.family":"STIXGeneral","font.size":10,"pdf.fonttype":42,"axes.spines.top":False,"axes.spines.right":False})
gw=G/"wall-curves.npz";sw=S/"dashboard/benchmark_wall_ns.npz"
assert sha(gw)==read(G/"paper-palette-provenance.json")["source_hashes"]["papers/applied-soft-computing/generated/wall-curves.npz"]
dashboard,dashboard_axes=plt.subplots(1,2,figsize=(6.48,2.55))
dashboard.subplots_adjust(left=.115,right=.975,bottom=.235,top=.76,wspace=.40)
dashboard_receipts={}
for panel,(cohort,path,stem) in enumerate([("G-set",gw,"gset"),("SNAP",sw,"snap")]):
    with np.load(path,allow_pickle=False) as z:
        x=z["grid"]/1e9 if cohort=="G-set" else z["x"];y=z["median"]
        if cohort=="G-set":np.testing.assert_allclose(y,np.median(z["graphmedian"],axis=1),atol=1e-9,rtol=0)
        else:np.testing.assert_allclose(y,np.median(z["quality"],axis=0),atol=1e-9,rtol=0)
    keep=x>0
    assert y.shape==(6,len(x)) and np.all(np.diff(x)>0)
    # Display limits only: retain original exact step paths and all source coordinates.
    if cohort=="G-set":
        xlim=(1e-5,10.)
        xticks=10.**np.arange(-5,2)
        ylim=(90.,98.)
        yticks=np.arange(90.,99.,2.)
        yformat="%.0f"
    else:
        xlim=(.1,1000.)
        xticks=10.**np.arange(-1,4)
        ylim=(100.,100.25)
        yticks=np.linspace(100.,100.25,6); yformat="%.2f"
    assert x[0]==0 and np.all(y[:,0]==y[0,0])
    # A log axis cannot represent zero. Carry the known initial incumbent
    # to the left display boundary if it precedes the first observed completion.
    # Never subtract the first completion time or modify a measured timestamp.
    anchor=bool(x[keep][0]>xlim[0])
    px=np.r_[xlim[0],x[keep]] if anchor else x[keep]
    py=np.column_stack((y[:,0],y[:,keep])) if anchor else y[:,keep]
    extend=x[-1]<xlim[1]
    # Both author-selected windows end inside their archived reporting horizons.
    assert not extend and not anchor
    fig,ax=plt.subplots(figsize=(4.35,2.9))
    fig.subplots_adjust(left=.20,right=.965,bottom=.23,top=.82)
    def draw_axis(ax):
        for k,name in enumerate(NAMES):
            ax.step(px,py[k],where="post",label=name,color=palette[name],lw=1.4)
            np.testing.assert_array_equal(ax.lines[-1].get_xdata()[int(anchor):],x[keep])
            np.testing.assert_array_equal(ax.lines[-1].get_ydata()[int(anchor):],y[k,keep])
        if extend:
            for k,name in enumerate(NAMES):
                ax.plot([x[-1],xlim[1]],[y[k,-1]]*2,color=palette[name],lw=1.4,linestyle=(0,(3,2)),alpha=.9)
            ax.text(.98,.04,"Dashed: retained final incumbent",transform=ax.transAxes,ha="right",va="bottom",fontsize=7,color=".35")
        ax.set(xscale="log",xlabel="Elapsed rounding time (s)",ylabel="Median reference quality (%)")
        from matplotlib.ticker import FixedLocator,LogFormatterMathtext,NullLocator,FormatStrFormatter
        ax.xaxis.set_major_locator(FixedLocator(xticks))
        ax.xaxis.set_major_formatter(LogFormatterMathtext(base=10))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.yaxis.set_major_locator(FixedLocator(yticks))
        ax.yaxis.set_major_formatter(FormatStrFormatter(yformat))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.set_xlim(*xlim);ax.set_ylim(*ylim)
        ax.spines["left"].set_position(("outward",5))
        ax.spines["bottom"].set_position(("outward",5))
        ax.spines["left"].set_bounds(*ylim)
        ax.spines["bottom"].set_bounds(*xlim)
        for side in ("left","bottom"):ax.spines[side].set_linewidth(.8)
        ax.tick_params(axis="both",which="major",direction="out",length=3.5,width=.8,pad=3,labelsize=9)
        ax.xaxis.labelpad=5;ax.yaxis.labelpad=5
        ax.grid(False)
    draw_axis(ax)
    da=dashboard_axes[panel]
    draw_axis(da)
    da.set(xlabel="",ylabel="")
    da.set_title(("(a) G-set","(b) SNAP/DIMACS10")[panel],fontsize=10,pad=5)
    assert len(da.lines)==6 and np.array_equal(da.get_xticks(),xticks)
    dashboard_receipts[stem]={"source_sha256":sha(path),"xlim_seconds":list(xlim),"ylim_percent":list(ylim),"source_points":len(x),"data_unchanged":True}
    leg=fig.legend(*ax.get_legend_handles_labels(),ncol=6,loc="upper center",
        bbox_to_anchor=(.5,.975),fontsize=7.5,frameon=False,
        handlelength=1.4,handletextpad=.4,columnspacing=.85,borderaxespad=0)
    assert not ax.collections and len(ax.lines)==(12 if extend else 6)
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    assert leg.get_window_extent(renderer).y0>ax.get_window_extent(renderer).y1
    assert np.array_equal(ax.get_xticks(),xticks) and len(ax.xaxis.get_minorticklocs())==0
    assert np.allclose(ax.get_xlim(),xlim) and np.allclose(ax.get_ylim(),ylim)
    for ext in ["pdf","png"]:fig.savefig(P/"figures"/(stem+"-seconds-median-log."+ext),dpi=300)
    receipt={"source_sha256":sha(path),"xlim_seconds":list(xlim),"ylim_percent":list(ylim),
        "xticks_seconds":xticks.tolist(),"yticks_percent":yticks.tolist(),"legend":"top outside, single row",
        "spine_offset_pt":5,"minor_ticks":False,"source_points":len(x),"plotted_positive_points":int(keep.sum()),
        "data_unchanged":True,"initial_zero_incumbent":float(y[0,0]),"initial_display_anchor":anchor,"first_positive_source_seconds":float(x[keep][0]),"archived_horizon_seconds":float(x[-1]),"dashed_retained_incumbent":bool(extend),"pdf_sha256":sha(P/"figures"/(stem+"-seconds-median-log.pdf")),
        "png_sha256":sha(P/"figures"/(stem+"-seconds-median-log.png"))}
    (OUT/(stem+"-figure-style.json")).write_text(json.dumps(receipt,indent=2)+"\n")
    plt.close(fig)
dashboard.text(.5,.035,"Elapsed rounding time (s)",ha="center",va="bottom",fontsize=10)
dashboard.text(.018,.50,"Median reference quality (%)",ha="center",va="center",rotation=90,fontsize=10)
dashboard_legend=dashboard.legend(*dashboard_axes[0].get_legend_handles_labels(),ncol=6,loc="upper center",
    bbox_to_anchor=(.5,.99),fontsize=9,frameon=False,handlelength=1.5,handletextpad=.4,columnspacing=1.1)
dashboard.canvas.draw()
renderer=dashboard.canvas.get_renderer()
assert all(dashboard_legend.get_window_extent(renderer).y0>ax.title.get_window_extent(renderer).y1 for ax in dashboard_axes)
for ax in dashboard_axes:
    assert not ax.collections and len(ax.lines)==6
    assert len(ax.xaxis.get_minorticklocs())==0
    assert ax.get_tightbbox(renderer).x0>=0 and ax.get_tightbbox(renderer).x1<=dashboard.bbox.x1
assert dashboard_axes[0].get_tightbbox(renderer).x1 < dashboard_axes[1].get_tightbbox(renderer).x0
for ext in ("pdf","png"):
    dashboard.savefig(P/"figures"/("median-convergence-dashboard."+ext),dpi=300)
dashboard_receipt={"panels":dashboard_receipts,"layout":"1x2, shared top legend and axis labels",
    "pdf_sha256":sha(P/"figures/median-convergence-dashboard.pdf"),
    "png_sha256":sha(P/"figures/median-convergence-dashboard.png")}
(OUT/"median-dashboard-figure.json").write_text(json.dumps(dashboard_receipt,indent=2)+"\n")
plt.close(dashboard)
(OUT/"manifest.json").write_text(json.dumps(dict(gset_graphs=71,snap_graphs=14,gset_starts=30,snap_starts=1,pairs=30,zero_policy="discard after 10-decimal pp rounding",test="two-sided exact conditional sign permutation of average absolute ranks",adjustment="Holm per cohort",source_hashes={str(p.relative_to(ROOT)):sha(p) for p in [gfile,raw,gw,sw]},no_optimization=True),indent=2)+"\n")
print("PASS E059: 30 signed-rank comparisons, two median plots")
