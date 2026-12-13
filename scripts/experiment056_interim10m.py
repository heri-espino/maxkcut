"""Frozen E056 10M interim report; verify all 19 source artifacts, then report."""
from pathlib import Path
import csv,json,hashlib,argparse,shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from experiment056_current_dashboard import verified,write,quality,bootstrap
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results/gset/experiment056-extreme-budget/interim-10m"
FIG=ROOT/"papers/hyperplane-sweep-unified/figures"
GRAPHS=("G1","G11","G22","G32","G43","G48")
METHODS=("gw","parallel-sweep32","parallel-sweep96")
NAMES=("GW","PHS32","PHS96")
COLORS=("#4477AA","#AA8800","#228833")
BUDGET=10_000_000
EXPECTED={(g,m) for g in GRAPHS for m in METHODS}|{("G55","gw")}
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":12,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18,"pdf.fonttype":42})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def page(title,subtitle=""):
    f=plt.figure(figsize=(11.7,8.3))
    f.text(.075,.94,title,fontsize=23,weight="bold",va="top")
    if subtitle:f.text(.075,.885,subtitle,fontsize=12,color="#475569",va="top")
    return f
def footer(f,t):f.text(.075,.035,t,fontsize=10,color="#475569")
def emit(pdf,f,name):
    f.savefig(OUT/"figures"/(name+".pdf"))
    pdf.savefig(f);plt.close(f)
def table(f,headers,rows,bbox,fs=13):
    ax=f.add_axes(bbox);ax.axis("off")
    t=ax.table(cellText=rows,colLabels=headers,loc="center",cellLoc="center",bbox=[0,0,1,1])
    t.auto_set_font_size(False);t.set_fontsize(fs)
    for (i,j),c in t.get_celld().items():
        c.set_edgecolor("#d9e1e8")
        c.set_facecolor("#e4ebf2" if i==0 else "#f4f6f8" if i%2==0 else "white")
        if i==0:c.set_text_props(weight="bold")
def main(source):
    OUT.mkdir(parents=True,exist_ok=True);(OUT/"figures").mkdir(exist_ok=True);FIG.mkdir(parents=True,exist_ok=True)
    data={};receipts=[];seen=set()
    for p in sorted(source.rglob("manifest.json")):
        meta=json.loads(p.read_text());i=meta["identity"];g,m=i["graph"],i["method"]
        if (g,m) not in EXPECTED:continue
        assert (g,m) not in seen;seen.add((g,m))
        assert i["machine"].upper()=="PCAG103A-15" and i["direction_cap"]==BUDGET and i["elapsed_cap_s"] is None
        assert sha(p.parent/"backend.json")==meta["backend_sha256"]
        meta,v=verified(p.parent,True)
        n=30 if m=="gw" else 3
        assert meta["complete"] and meta["completed_starts"]==n and len(v)==n
        assert set(v)=={(g,m,s) for s in range(1,n+1)}
        assert all(r["stop"]=="direction_cap" and int(r["directions"])==BUDGET for _,_,r in v.values())
        data.update(v)
        dest=OUT/"data"/(g+"-"+m);dest.mkdir(parents=True,exist_ok=True)
        for name in ("manifest.json","backend.json","per_start.csv","trajectories.npz","gw_targets.csv"):
            f=p.parent/name
            if f.exists() and f.resolve()!=(dest/name).resolve():shutil.copy2(f,dest/name)
        backend=json.loads((p.parent/"backend.json").read_text())
        receipts.append(dict(graph=g,method=m,starts=n,artifact=p.parent.name,manifest_sha256=sha(p),trajectory_sha256=meta["paths_sha256"],backend=backend["backend"],source_run=49021274543))
    assert seen==EXPECTED and len(data)==246
    write(OUT/"source_provenance.csv",receipts)
    write(OUT/"per_start.csv",[v[2] for v in data.values()])
    targets=[]
    for g in (*GRAPHS,"G55"):
        with (OUT/"data"/(g+"-gw")/"gw_targets.csv").open(newline="") as f:targets.extend(csv.DictReader(f))
    assert len(targets)==1680
    write(OUT/"gw_targets.csv",targets)
    best=[];pair=[];wtl=[];graphstats=[]
    for g in (*GRAPHS,"G55"):
        row={"graph":g}
        for m in METHODS:
            rr=[v[2] for (gg,mm,s),v in data.items() if gg==g and mm==m]
            row[m+"_best"]=max(float(r["best"]) for r in rr) if rr else ""
            row[m+"_starts"]=len(rr)
            if rr:
                graphstats.append(dict(graph=g,method=m,starts=len(rr),mean_cut=np.mean([float(r["best"]) for r in rr]),median_cut=np.median([float(r["best"]) for r in rr]),best_cut=row[m+"_best"],mean_quality=np.mean([float(r["quality"]) for r in rr]),median_seconds=np.median([float(r["seconds"]) for r in rr])))
        best.append(row)
        if g not in GRAPHS:continue
        for s in range(1,4):
            gw=data[g,"gw",s][2]
            for m in METHODS[1:]:
                r=data[g,m,s][2];assert float(gw["reference"])==float(r["reference"]) and float(gw["initial"])==float(r["initial"])
                delta=float(r["best"])-float(gw["best"]);ref=float(r["reference"])
                pair.append(dict(graph=g,start=s,method=m,gw_cut=float(gw["best"]),sweep_cut=float(r["best"]),difference_cut=delta,difference_pp=100*delta/ref,gw_seconds=float(gw["seconds"]),sweep_seconds=float(r["seconds"]),reference=ref))
    for m in METHODS[1:]:
        z=[r for r in pair if r["method"]==m];d=np.array([r["difference_cut"] for r in z]);q=np.array([r["difference_pp"] for r in z]).reshape(6,3)
        ci=bootstrap(q.mean(1))
        wtl.append(dict(method=m,wins=int((d>0).sum()),ties=int((d==0).sum()),losses=int((d<0).sum()),pairs=len(z),mean_difference_cut=d.mean(),mean_difference_pp=q.mean(),ci_low=ci[0],ci_high=ci[1]))
    assert all((r["wins"],r["ties"],r["losses"])==(15,3,0) for r in wtl)
    expected=[[11488,11538,11542],[548,554,554],[13069,13137,13118],[1338,1360,1360],[6559,6599,6586],[6000,6000,6000]]
    assert [[int(r[m+"_best"]) for m in METHODS] for r in best[:6]]==expected
    assert best[-1]["gw_best"]==9972
    write(OUT/"per_graph_best.csv",best);write(OUT/"per_graph.csv",graphstats);write(OUT/"paired_differences.csv",pair);write(OUT/"paired_wtl.csv",wtl)
    grid=np.unique(np.r_[0.,np.geomspace(1,BUDGET,250),[10**j for j in range(8)]])
    q=np.array([[[[quality(data[g,m,s],n) for n in grid] for s in range(1,4)] for m in METHODS] for g in GRAPHS])
    assert np.isfinite(q).all()
    rng=np.random.default_rng(5601);ix=rng.integers(6,size=(10000,6))
    curves=[]
    for typ in ("mean","median"):
        v=q.mean(2) if typ=="mean" else np.median(q,axis=2)
        c=v.mean(0) if typ=="mean" else np.median(v,axis=0)
        lo,hi=np.quantile(v[ix].mean(1),[.025,.975],axis=0) if typ=="mean" else np.quantile(v,[.25,.75],axis=0)
        for k,m in enumerate(METHODS):
            curves.extend(dict(stat=typ,method=m,budget=x,center=y,low=l,high=h) for x,y,l,h in zip(grid,c[k],lo[k],hi[k]))
    write(OUT/"matched_curves.csv",curves)
    snaps=[]
    for n in (10000,100000,1000000,BUDGET):
        j=int(np.flatnonzero(grid==n)[0])
        for k,m in enumerate(METHODS):
            v=q[:,k,:,j];gm=v.mean(1);md=np.median(v,axis=1);ci=bootstrap(gm)
            snaps.append(dict(budget=n,method=m,graphs=6,starts=3,mean_quality=gm.mean(),median_quality=np.median(md),q25=np.quantile(md,.25),q75=np.quantile(md,.75),ci_low=ci[0],ci_high=ci[1],mean_gap_vs_gw=(v-q[:,0,:,j]).mean()))
    write(OUT/"matched_budget_summary.csv",snaps)
    att=[]
    for kind in ("paired","best-of-30"):
        for m in ("random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96"):
            z=[r for r in targets if r["target_kind"]==kind and r["target_method"]==m];assert len(z)==210
            for n in (0,1,10,100,1000,10000,100000,1000000,BUDGET):
                h=sum(r["hit"]=="True" and int(r["first_direction"])<=n for r in z)
                att.append(dict(target_kind=kind,target_method=m,budget=n,targets=len(z),matched=h,fraction=h/len(z)))
    write(OUT/"target_attainment.csv",att)
    with PdfPages(OUT/"Experiment056_Interim_10M_Report.pdf") as pdf:
        f=page("Can ten million random hyperplanes catch a sweep?","Experiment056 | Frozen interim numerical report | PCAG103A-15")
        f.text(.075,.74,"2.46 billion",fontsize=40,weight="bold",color="#23466c");f.text(.075,.675,"evaluated directions in 246 completed trajectories",fontsize=16)
        f.text(.075,.53,"15 wins / 3 ties / 0 losses",fontsize=29,weight="bold",color="#228833");f.text(.075,.47,"for each parallel method versus GW on the 18 matched starts",fontsize=16)
        f.text(.075,.35,"Six graphs with all three methods complete; G55 has GW only.",fontsize=14)
        f.text(.075,.29,"Each trajectory evaluates exactly 10,000,000 post-initial directions.",fontsize=14)
        f.text(.075,.23,"GW: 30 starts per graph. PHS32 / PHS96: 3 matched starts per graph.",fontsize=14)
        f.text(.075,.17,"Identical frozen E038 factors; independent E056 proposal streams.",fontsize=14)
        footer(f,"Not the full planned benchmark. Equal directions are not equal time or equal cut evaluations.")
        emit(pdf,f,"overview")
        f=page("Best observed cut by graph","GW receives ten times as many starts as each sweep method.")
        table(f,["Graph","GW (30)","PHS32 (3)","PHS96 (3)"],[[r["graph"]]+[f'{int(r[m+"_best"]):,}' if r[m+"_best"]!="" else "Pending" for m in METHODS] for r in best],[.10,.20,.80,.59],16)
        footer(f,"Best across all available starts; this table is not a paired-start comparison.")
        emit(pdf,f,"best_cut_table")
        f=page("Best-cut gains over GW","Each bar is a cut difference on one graph; different graph scales are kept explicit.")
        ax=f.add_axes([.10,.14,.82,.64]);x=np.arange(6)
        for k,m in enumerate(METHODS[1:]):
            v=[r[m+"_best"]-r["gw_best"] for r in best[:6]]
            ax.bar(x+(k-.5)*.32,v,.30,label=NAMES[k+1],color=COLORS[k+1])
        ax.set(xticks=x,xticklabels=GRAPHS,ylabel="Best cut minus best GW cut");ax.legend()
        footer(f,"All 30 GW starts versus three PHS starts. G55 excluded from this matched graph plot.")
        emit(pdf,f,"best_cut_gains")
        f=page("Paired differences at ten million directions","One point per graph-start pair. Positive values favor the sweep method.")
        ax=f.add_axes([.13,.13,.80,.67]);labs=[f"{g} / {s}" for g in GRAPHS for s in range(1,4)];y=np.arange(18)
        for k,m in enumerate(METHODS[1:]):
            z=[r for r in pair if r["method"]==m];ax.scatter([r["difference_pp"] for r in z],y+(k-.5)*.24,label=NAMES[k+1],color=COLORS[k+1],s=38)
        ax.axvline(0,color="black",lw=.8);ax.set(yticks=y,yticklabels=labs,xlabel="Reference quality difference (percentage points)");ax.invert_yaxis();ax.legend()
        footer(f,"15 wins and 3 ties for each PHS method; the three ties come from G48.")
        emit(pdf,f,"paired_differences")
        f=page("Matched-start win, tie and loss counts","18 comparisons per method; six graphs with three common starts.")
        ax=f.add_axes([.16,.26,.75,.46]);ax.barh([0,1],[15,15],color="#228833",label="Wins");ax.barh([0,1],[3,3],left=[15,15],color="#a3a3a3",label="Ties")
        for y0 in (0,1):ax.text(7.5,y0,"15 wins",ha="center",va="center",color="white",weight="bold");ax.text(16.5,y0,"3 ties",ha="center",va="center",weight="bold")
        ax.set(yticks=[0,1],yticklabels=NAMES[1:],xlim=(0,18),xlabel="Matched starts");ax.invert_yaxis()
        footer(f,"No losses in this completed subset. Starts within a graph are not independent graph replicates.")
        emit(pdf,f,"paired_wtl")
        for typ in ("mean","median"):
            f=page(f"{typ.capitalize()} quality over seven sampling decades","Six matched graphs; three starts per graph. Dotted lines mark 10K and 10M.")
            ax=f.add_axes([.11,.14,.82,.66])
            for k,m in enumerate(METHODS):
                z=[r for r in curves if r["stat"]==typ and r["method"]==m];xx=np.array([r["budget"] for r in z]);ok=xx>0
                c=np.array([r["center"] for r in z]);lo=np.array([r["low"] for r in z]);hi=np.array([r["high"] for r in z])
                ax.step(xx[ok],c[ok],where="post",label=NAMES[k],color=COLORS[k]);ax.fill_between(xx[ok],lo[ok],hi[ok],step="post",color=COLORS[k],alpha=.12)
            for n in (10000,BUDGET):ax.axvline(n,color=".6",ls=":")
            ax.set(xscale="log",xlabel="Post-initial directions",ylabel="Reference quality (%)");ax.legend()
            footer(f,"Pointwise graph-bootstrap 95% bands (mean) or IQR of graph medians (median); descriptive, n=6.")
            emit(pdf,f,"matched_"+typ)
        f=page("Improvement over random sampling","Paired graph-equal mean quality difference at each observed budget.")
        ax=f.add_axes([.11,.14,.82,.66])
        for k,m in enumerate(METHODS[1:]):
            v=(q[:,k+1]-q[:,0]).mean(1);c=v.mean(0);lo,hi=np.quantile(v[ix].mean(1),[.025,.975],axis=0);ok=grid>0
            ax.step(grid[ok],c[ok],where="post",color=COLORS[k+1],label=NAMES[k+1]);ax.fill_between(grid[ok],lo[ok],hi[ok],step="post",color=COLORS[k+1],alpha=.14)
        ax.axhline(0,color=".5");ax.set(xscale="log",xlabel="Directions",ylabel="Mean difference vs GW (pp)");ax.legend()
        footer(f,"95% paired graph-bootstrap intervals; no simultaneous or population inference.")
        emit(pdf,f,"paired_budget_gap")
        f=page("Observed runtime versus terminal quality","Equal directions, unequal computational work. Each point is a matched trajectory.")
        ax=f.add_axes([.11,.14,.82,.66])
        for k,m in enumerate(METHODS):
            z=[data[g,m,s][2] for g in GRAPHS for s in range(1,4)]
            ax.scatter([float(r["seconds"]) for r in z],[float(r["quality"]) for r in z],color=COLORS[k],label=NAMES[k],s=45)
        ax.set(xscale="log",xlabel="Measured active elapsed seconds",ylabel="Reference quality (%)");ax.legend()
        footer(f,"CPU-only execution, 32 logical threads; no claim of equal-time superiority.")
        emit(pdf,f,"quality_time")
        f=page("GW attainment of fixed historical sweep targets","Seven complete GW graphs x 30 starts; target families from E038.")
        axs=[f.add_axes([.10,.16,.37,.60]),f.add_axes([.57,.16,.36,.60])]
        for ax,kind in zip(axs,("paired","best-of-30")):
            for m in ("random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96"):
                z=[r for r in att if r["target_kind"]==kind and r["target_method"]==m and r["budget"]>0]
                ax.step([r["budget"] for r in z],[r["fraction"] for r in z],where="post",label=m.replace("random-sweep","HS").replace("centroid-sweep","CHS").replace("parallel-sweep","PHS"))
            ax.set(xscale="log",xlabel="GW directions",ylabel="Fraction matched",ylim=(-.02,1.02),title=kind);ax.legend(fontsize=10)
        footer(f,"Nonattainment by 10M is right-censoring, not proof of impossibility.")
        emit(pdf,f,"target_attainment")
        f=page("Ten-thousand to ten-million comparison","Same six matched graphs and starts, evaluated on the same continuing trajectories.")
        table(f,["Directions","GW mean (%)","PHS32 mean (%)","PHS96 mean (%)"],[[f"{n:,}"]+[f'{next(r["mean_quality"] for r in snaps if r["budget"]==n and r["method"]==m):.4f}' for m in METHODS] for n in (10000,100000,1000000,BUDGET)],[.09,.32,.82,.43],15)
        f.text(.09,.22,"The separate three-graph calibration is preserved in the current-results dashboard.",fontsize=12)
        footer(f,"The cohort is fixed within this table. Do not pool with the three-graph 100K calibration.")
        emit(pdf,f,"budget_table")
    # Compact paper figure: raw paired normalized improvements and all matched budget means.
    f,axs=plt.subplots(1,2,figsize=(7.2,3.2),layout="constrained")
    for k,m in enumerate(METHODS):
        v=q[:,k].mean((0,1));ok=grid>0
        axs[0].step(grid[ok],v[ok],where="post",color=COLORS[k],label=NAMES[k])
    axs[0].set(xscale="log",xlabel="Directions",ylabel="Mean quality (%)");axs[0].legend(fontsize=8)
    for k,m in enumerate(METHODS[1:]):
        z=[r for r in pair if r["method"]==m];axs[1].scatter(np.arange(18)+(k-.5)*.22,[r["difference_pp"] for r in z],s=12,color=COLORS[k+1],label=NAMES[k+1])
    axs[1].axhline(0,color=".5",lw=.8);axs[1].set(xticks=[1,4,7,10,13,16],xticklabels=GRAPHS,xlabel="Graph (three starts each)",ylabel="Gain vs GW (pp)")
    axs[1].legend(fontsize=8)
    f.savefig(FIG/"e056-interim-10m.pdf");plt.close(f)
    manifest=dict(source_run=49021274543,snapshot="19 completed jobs, frozen 2026-12-13",complete_snapshot=True,full_experiment_complete=False,graphs_gw=7,graphs_matched=6,paths=246,directions=2460000000,matched_pairs_per_method=18,artifact_count=19,source_manifests={r["artifact"]:r["manifest_sha256"] for r in receipts})
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print("PASS: 19 verified jobs, 246 paths, 2.46B directions, both 15/3/0 contrasts.",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,default=OUT/"data");main(p.parse_args().source)
