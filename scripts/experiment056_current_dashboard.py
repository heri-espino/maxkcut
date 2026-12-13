"""E056 current report: frozen calibration and optional verified 10M artifact snapshot."""
from pathlib import Path
import argparse,csv,json,hashlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"results/gset/experiment056-extreme-budget/dashboard"
PAPER=ROOT/"papers/hyperplane-sweep-unified/figures"
GRAPHS=("G1","G22","G81")
METHODS=("gw","kmeansnm","random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96")
NAMES=("GW","KMeansNM","HS","CHS","PHS32","PHS96")
COLORS=("#4477AA","#AA3377","#228833","#CC6677","#AA8800","#66AACC")
TARGETS=METHODS[2:]
DECADES=np.array([1,10,100,1000,10000,100000])
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":12,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.2,"pdf.fonttype":42})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def write(p,r):
    if not r:return
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def verified(folder,ten=False):
    m=json.loads((folder/"manifest.json").read_text())
    assert sha(folder/"trajectories.npz")==m["paths_sha256"]
    assert sha(folder/"per_start.csv")==m["summary_sha256"]
    if m.get("targets_sha256"):assert sha(folder/"gw_targets.csv")==m["targets_sha256"]
    rows=read(folder/"per_start.csv");data={}
    with np.load(folder/"trajectories.npz",allow_pickle=False) as z:
        for r in rows:
            key=f"{int(r['start']):02d}_{r['method']}"
            a=z[key+"_events"];b=z[key+"_records"]
            assert b[-1,-1]==a[-1,-1]==float(r["best"])
            assert np.all(np.diff(b[:,-1])>0)
            if ten:assert int(r["directions"])==10_000_000 and a[-1,1]==10_000_000
            data[r["graph"],r["method"],int(r["start"])]=(a,b,r)
    return m,data
def quality(v,n):
    a,b,r=v
    if r["method"]=="kmeansnm":return np.nan
    horizon=float(a[-1,1])
    if r["stop"]=="direction_cap":horizon=float(r["direction_cap"])
    if n>horizon:return np.nan
    ix=np.searchsorted(b[:,1],n,side="right")-1
    return 100*b[ix,-1]/float(r["reference"])
def norm(r,col):return 100*float(r[col])/float(r["reference"])
def stat(a):
    if not np.isfinite(a).all():return (np.nan,)*4
    means=a.mean(1);med=np.median(a,axis=1)
    return means.mean(),np.median(med),np.quantile(med,.25),np.quantile(med,.75)
def bootstrap(a):
    rng=np.random.default_rng(5601)
    return np.quantile(a[rng.integers(len(a),size=(10000,len(a)))].mean(1),[.025,.975])
def footer(fig,text):
    fig.text(.06,.025,text,fontsize=9,color="#444444",ha="left")
def save(pdf,fig,name):
    fig.savefig(OUT/"figures"/(name+".pdf"),bbox_inches="tight")
    pdf.savefig(fig);plt.close(fig)
def main(artifacts):
    OUT.mkdir(parents=True,exist_ok=True);(OUT/"figures").mkdir(exist_ok=True);PAPER.mkdir(parents=True,exist_ok=True)
    data={};target=[]
    for g in GRAPHS:
        d=OUT/"data"/"calibration"/g;m,v=verified(d)
        assert m["complete"] and m["completed_starts"]==3 and len(v)==18
        data.update(v);target.extend(read(d/"gw_targets.csv"))
    assert len(data)==54 and len(target)==72
    summary=[];snapshot=[]
    for N in (10000,100000):
        for k,m in enumerate(METHODS):
            a=np.array([[quality(data[g,m,s],N) for s in range(1,4)] for g in GRAPHS])
            valid=np.isfinite(a).all(1)
            for i,g in enumerate(GRAPHS):
                for j,s in enumerate(range(1,4)):
                    snapshot.append(dict(budget=N,graph=g,start=s,method=m,quality=a[i,j] if np.isfinite(a[i,j]) else "",observed=bool(np.isfinite(a[i,j]))))
            z=stat(a);b=bootstrap(a.mean(1)) if valid.all() else [np.nan,np.nan]
            summary.append(dict(budget=N,method=m,complete_graphs=int(valid.sum()),total_graphs=3,observed_starts=int(np.isfinite(a).sum()),mean=z[0],median=z[1],q25=z[2],q75=z[3],ci_low=b[0],ci_high=b[1]))
    write(OUT/"budget_snapshots.csv",snapshot);write(OUT/"budget_summary.csv",summary)
    np.testing.assert_allclose([r["mean"] for r in summary if r["budget"]==10000 and r["method"] in ("gw","parallel-sweep32","parallel-sweep96")],[95.36247482389949,96.15198912956083,96.19759690996072],rtol=0,atol=1e-10)
    full=np.geomspace(1,1e5,240);grid=np.unique(np.r_[full,DECADES])
    historical=np.array([[ [norm(data[g,m,s][2],"historical_cut") for s in range(1,4)] for g in GRAPHS] for m in METHODS])
    gw10=np.array([[quality(data[g,"gw",s],10000) for s in range(1,4)] for g in GRAPHS])
    ten={};receipts=[]
    if artifacts and artifacts.exists():
        allowed={(g,m) for g in ("G1","G11","G22","G32","G43","G48") for m in ("gw","parallel-sweep32","parallel-sweep96")}|{("G55","gw")}
        for p in artifacts.rglob("manifest.json"):
            m=json.loads(p.read_text());ident=m["identity"];key=(ident["graph"],ident["method"])
            if key not in allowed:continue
            m,v=verified(p.parent,True)
            assert m["complete"] and len(v)==(30 if key[1]=="gw" else 3)
            assert not(set(v)&set(ten))
            ten.update(v);receipts.append(dict(graph=key[0],method=key[1],manifest_sha256=sha(p),artifact=p.parent.name,starts=len(v)))
    write(OUT/"ten_million_snapshot_provenance.csv",receipts)
    paired=[g for g in ("G1","G11","G22","G32","G43","G48") if all((g,m,s) in ten for m in ("gw","parallel-sweep32","parallel-sweep96") for s in range(1,4))]
    if ten:write(OUT/"ten_million_snapshot.csv",[v[2] for v in ten.values()])
    with PdfPages(OUT/"Experiment056_Current_Results_Dashboard.pdf") as pdf:
        fig=plt.figure(figsize=(11.7,8.3));fig.text(.07,.89,"Can random sampling catch hyperplane sweep?",fontsize=27,weight="bold")
        fig.text(.07,.82,"Experiment056 | Interim evidence",fontsize=17,color="#4477AA")
        fig.text(.07,.68,"10,000 directions",fontsize=24,weight="bold")
        fig.text(.07,.60,"GW 95.362%     PHS32 96.152%     PHS96 96.198%",fontsize=18)
        fig.text(.07,.49,"0 / 36 paired sweep targets reached by GW at 10K",fontsize=19)
        fig.text(.07,.38,"100K: 2 / 36 paired targets reached; 0 / 36 elite targets.",fontsize=16)
        fig.text(.07,.25,"Three calibration graphs, three paired starts each; fixed E038 factors.",fontsize=13)
        fig.text(.07,.18,f"10M snapshot: {len(ten)} artifact-verified paths; {len(paired)} complete matched graphs.",fontsize=13)
        footer(fig,"Pilot only. Direction budgets are not equal time or equal numbers of candidate partitions.")
        save(pdf,fig,"overview")
        for typ in ("mean","median"):
            fig,ax=plt.subplots(figsize=(11.7,8.3));fig.subplots_adjust(bottom=.16)
            for k,m in enumerate(METHODS):
                a=np.array([[[quality(data[g,m,s],n) for n in grid] for s in range(1,4)] for g in GRAPHS])
                ok=np.isfinite(a).all((0,1))
                if not ok.any():continue
                v=a[:,:,ok]
                if typ=="mean":
                    vals=v.mean(1);center=vals.mean(0);rng=np.random.default_rng(5601);lo,hi=np.quantile(vals[rng.integers(3,size=(10000,3))].mean(1),[.025,.975],axis=0)
                else:
                    vals=np.median(v,axis=1);center=np.median(vals,axis=0);lo,hi=np.quantile(vals,[.25,.75],axis=0)
                ax.step(grid[ok],center,where="post",color=COLORS[k],label=NAMES[k]);ax.fill_between(grid[ok],lo,hi,step="post",color=COLORS[k],alpha=.13)
            ax.axvline(1e4,color="0.5",ls=":");ax.set(xscale="log",xlabel="Post-initial directions",ylabel="Reference quality (%)",title=f"Calibration | {typ} convergence")
            ax.legend(ncol=2);footer(fig,"Fixed three-graph cohort; curves stop at observed support. KMeansNM has no random direction axis.")
            save(pdf,fig,"directions_"+typ)
        fig,axs=plt.subplots(1,2,figsize=(11.7,8.3));fig.subplots_adjust(bottom=.18,wspace=.35)
        for ax,N in zip(axs,(10000,100000)):
            q=[r for r in summary if r["budget"]==N];vals=[r["mean"] for r in q]
            for k,r in enumerate(q):
                if np.isfinite(r["mean"]):ax.bar(k,r["mean"],color=COLORS[k]);ax.text(k,r["mean"]+.08,f'{r["mean"]:.2f}',ha="center",fontsize=9)
                else:ax.text(k,93.2,f'{r["complete_graphs"]}/3\ngraphs',ha="center",fontsize=9)
            ax.set(xticks=range(6),xticklabels=NAMES,ylim=(93,97.5),title=f"{N:,} directions",ylabel="Mean reference quality (%)");ax.tick_params(axis="x",rotation=35)
        footer(fig,"Blank bars: incomplete budget support (or natural-stopping KMeansNM). No extrapolated values. Truncated y-axis.")
        save(pdf,fig,"budget_snapshots")
        fig,ax=plt.subplots(figsize=(11.7,8.3));fig.subplots_adjust(bottom=.17)
        values=historical.mean((1,2));ax.bar(NAMES,values,color=COLORS,label="E038 terminal")
        ax.axhline(gw10.mean(),color="black",ls="--",label="New GW at 10K")
        ax.set(ylim=(93,97.5),ylabel="Mean reference quality (%)",title="Fixed E038 terminal solutions vs new GW at 10K");ax.legend()
        footer(fig,"Same 9 graph-start pairs, same factors; E038 patience-based targets, not equal direction or time budgets.")
        save(pdf,fig,"historical_targets")
        fig,axs=plt.subplots(1,2,figsize=(11.7,8.3));fig.subplots_adjust(bottom=.17,wspace=.30)
        for ax,kind in zip(axs,("paired","best-of-30")):
            for m in TARGETS:
                z=[r for r in target if r["target_method"]==m and r["target_kind"]==kind];assert len(z)==9
                y=[sum(r["hit"]=="True" and int(r["first_direction"])<=n for r in z)/len(z) for n in DECADES]
                k=METHODS.index(m);ax.step(DECADES,y,where="post",color=COLORS[k],label=NAMES[k])
            ax.axvline(10000,color="0.5",ls=":");ax.set(xscale="log",xlabel="GW random directions",ylabel="Target attainment",ylim=(-.02,1.02),title=kind);ax.legend()
        footer(fig,"Each curve has 9 fixed targets. Failure by the observed budget is right-censoring, not impossibility.")
        save(pdf,fig,"target_attainment")
        fig,axs=plt.subplots(1,3,figsize=(11.7,8.3));fig.subplots_adjust(bottom=.16,wspace=.45)
        for ax,g in zip(axs,GRAPHS):
            for k,m in enumerate(METHODS):
                a=np.array([[quality(data[g,m,s],n) for n in grid] for s in range(1,4)]);ok=np.isfinite(a).all(0)
                if ok.any():ax.step(grid[ok],a[:,ok].mean(0),where="post",color=COLORS[k],label=NAMES[k])
            ax.set(xscale="log",xlabel="Directions",ylabel="Reference quality (%)",title=g)
        axs[0].legend(fontsize=9)
        footer(fig,"Per-graph pilot means over three starts. Unobserved budgets are omitted.")
        save(pdf,fig,"per_graph")
        fig,ax=plt.subplots(figsize=(11.7,8.3));fig.subplots_adjust(bottom=.18)
        if paired:
            for k,m in enumerate(("gw","parallel-sweep32","parallel-sweep96")):
                rows=[ten[g,m,s][2] for g in paired for s in range(1,4)]
                q=[float(r["quality"]) for r in rows];t=[float(r["seconds"]) for r in rows]
                ax.scatter(t,q,label=NAMES[METHODS.index(m)],color=COLORS[METHODS.index(m)],s=40)
            ax.set(xscale="log",xlabel="Measured elapsed seconds",ylabel="Reference quality (%)",title=f"10M interim matched cohort | {len(paired)} graphs x 3 starts");ax.legend()
        else:
            ax.axis("off");ax.text(.5,.55,"10M results pending artifact verification",ha="center",fontsize=19,transform=ax.transAxes)
        footer(fig,"Snapshot of completed jobs only. No inference to the planned 71-graph benchmark.")
        save(pdf,fig,"ten_million_snapshot")
    # Publication figure: two panels, strictly matched supported direction means and fixed-target attainment.
    fig,axs=plt.subplots(1,2,figsize=(7.2,3.3),layout="constrained")
    for m in ("gw","parallel-sweep32","parallel-sweep96"):
        k=METHODS.index(m);v=np.array([[[quality(data[g,m,s],n) for n in grid] for s in range(1,4)] for g in GRAPHS])
        ok=np.isfinite(v).all((0,1));axs[0].step(grid[ok],v[:,:,ok].mean((0,1)),where="post",label=NAMES[k],color=COLORS[k])
    axs[0].set(xscale="log",xlabel="Directions",ylabel="Mean reference quality (%)");axs[0].legend(fontsize=8)
    for m in TARGETS:
        z=[r for r in target if r["target_method"]==m and r["target_kind"]=="paired"]
        y=[sum(r["hit"]=="True" and int(r["first_direction"])<=n for r in z)/len(z) for n in DECADES]
        k=METHODS.index(m);axs[1].step(DECADES,y,where="post",label=NAMES[k],color=COLORS[k])
    axs[1].set(xscale="log",xlabel="GW directions",ylabel="Fraction of paired targets",ylim=(-.015,.25));axs[1].legend(fontsize=8)
    for ax in axs:ax.axvline(1e4,color=".5",ls=":")
    fig.savefig(PAPER/"e056-pilot-budget.pdf");plt.close(fig)
    (OUT/"manifest.json").write_text(json.dumps(dict(calibration_graphs=3,calibration_starts=9,calibration_trajectories=54,ten_million_artifact_paths=len(ten),matched_ten_million_graphs=paired,ten_million_complete=False,source_calibration_commit="3e73e66daba9373d7f84fa1c18c40e87eb9a1e91",source_calibration_run=49008755690,source_ten_million_run=49021274543),indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path);main(p.parse_args().artifacts)
