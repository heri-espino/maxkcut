"""Report-only E058 dashboard, adapted from experiment038_six_method_dashboards.
All curves are reconstructed from immutable, SHA-256 checked compact trajectories.
No optimization, extrapolated improvements, or within-start confidence intervals.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, platform
from pathlib import Path
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D

METHODS=("gw","kmeansnm","random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96")
NAMES=("GW","KMeansNM","HS","CHS","PHS32","PHS96")
# Same STIX typography and method colors as E038 six-method report.
COLORS=("#4477AA","#AA3377","#228833","#CC6677","#AA8800","#66CCEE")
STYLES=("--",":","-","-.","--","-")
CLOCKS={"rounds":"Post-initial rounds (batches for PHS)",
        "directions":"Cumulative proposed directions",
        "wall_ns":"Elapsed search time (s)",
        "cpu_ns":"Process CPU time (s)"}
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":11,
 "axes.labelsize":10,"axes.titlesize":12,"legend.fontsize":9,"pdf.fonttype":42,
 "axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18,
 "figure.dpi":150})
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding="utf-8"))
def write_csv(p, rows):
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def same(a,b): np.testing.assert_allclose(a,b,rtol=0,atol=1e-8)
def load(src):
    folder=src/"six-method-pilot"; m=read(folder/"manifest.json"); rows=m["records"]
    assert not m["failures"] and m["expected"]==len(rows)==90 and m["settings"]["starts"]==1
    cov=read(src/"coverage.json");assert cov["requested"]==17 and not cov["failed"]
    graphs=list(dict.fromkeys(r["graph"] for r in rows));assert len(graphs)==15
    assert set((r["graph"],r["method"],r["start"]) for r in rows)=={(g,k,0) for g in graphs for k in METHODS}
    runs={};factors=[];receipts={}
    for g in graphs:
        rec=read(src/g/"p100"/"result.json");receipts[g]=rec
        for rank in ([100,25,50] if g=="great-britain" else [100]):
            p=src/g/("p"+str(rank))/"result.json";f=read(p)
            assert f["graph"]==g and f["rank"]==rank and f["machine"].upper()=="PCAG103A-15"
            factors.append(dict(graph=g,rank=rank,n=f["n"],m=f["m"],sweeps=f["state"]["sweeps"],
                converged=f["state"]["converged"],solver_seconds=f["state"]["elapsed_seconds"],
                objective=f["objective_audit"],gw_best=f["gw_best"],stop=f["stop"],
                factor_sha256=f["factor_sha256"],receipt_sha256=sha(p)))
    for r in rows:
        g=r["graph"];k=r["method"];f=receipts[g];p=folder/r["path"]
        assert p.parent==folder and sha(p)==r["sha256"] and r["rank"]==100
        assert r["factor_sha256"]==f["factor_sha256"] and r["graph_sha256"]==f["graph_csr_file_sha256"]
        assert r["reference"]==f["reference"] and r["machine"].upper()=="PCAG103A-15"
        with np.load(p,allow_pickle=False) as z:
            d={k:z[k].copy() for k in ("cut","best","wall_ns","cpu_ns","directions","intervals")}
            assert str(z["reason"].item())==r["reason"]
            d["rounds"]=np.arange(len(d["best"]))
            assert all(a.ndim==1 and len(a)==r["rounds"]+1 for a in d.values())
            assert np.isfinite(d["cut"]).all()
            same(d["best"],np.maximum.accumulate(d["cut"]))
            same([d["cut"][0],d["best"][-1],d["directions"][-1],d["intervals"][-1]],
                 [r["initial_cut"],r["best_cut"],r["directions"],r["intervals"]])
            for key,field in [("wall_ns","wall_seconds"),("cpu_ns","cpu_seconds")]:
                same(d[key][-1]/1e9,r[field])
                assert d[key][0]==0 and np.all(np.diff(d[key])>=0)
                d[key]=d[key]/1e9
            assert np.all(np.diff(d["directions"])=={"parallel-sweep32":32,"parallel-sweep96":96}.get(k,1))
            assert np.all(np.diff(d["intervals"])>=0)
        runs[g,k]=d
    for g in graphs:
        assert len({runs[g,k]["cut"][0] for k in METHODS})==1
    refs={g:receipts[g]["reference"] for g in graphs}
    good=[g for g in graphs if refs[g] is not None and refs[g]>0]
    assert len(good)==14 and set(graphs)-set(good)=={"adaptive"}
    return m,rows,graphs,refs,good,runs,factors

def handles():
    return [Line2D([0],[0],color=c,ls=s,lw=1.6,label=n) for c,s,n in zip(COLORS,STYLES,NAMES)]
def footer(fig,desc):
    fig.text(.5,.014,desc,ha="center",fontsize=8,color=".35")
def endpage(pdf,fig,title,desc):
    fig.suptitle(title,fontsize=15,fontweight="semibold")
    footer(fig,desc);pdf.savefig(fig);plt.close(fig)
def subplots(n,m,size):
    fig,ax=plt.subplots(n,m,figsize=size,squeeze=False)
    fig.subplots_adjust(left=.095,right=.965,top=.89,bottom=.115,wspace=.35,hspace=.48)
    return fig,ax
def legend(fig):
    fig.legend(handles=handles(),loc="lower center",bbox_to_anchor=(.5,.038),ncol=6,frameon=False)
def eval_step(x,y,grid):
    idx=np.searchsorted(x,grid,side="right")-1
    assert np.all(idx>=0)
    a=y[idx].copy();a[grid==0]=y[0]
    return a
def axis_scale(ax,grid,clock):
    positive=grid[grid>0]
    ax.set_xscale("symlog",linthresh=1 if clock in ("rounds","directions") else max(.001,float(positive.min()) if len(positive) else .001))
def quality(d,ref):
    return d["best"] if ref is None else 100*d["best"]/ref
def graph_pages(pdf,runs,graphs,refs,clock):
    horizon=max(runs[g,k][clock][-1] for g in graphs for k in METHODS)
    for i in range(0,len(graphs),6):
        fig,axs=subplots(3,2,(11.7,10.4))
        for j,ax in enumerate(axs.flat):
            if i+j>=len(graphs):ax.set_visible(False);continue
            g=graphs[i+j];ref=refs[g]
            for k,(m,c,s) in enumerate(zip(METHODS,COLORS,STYLES)):
                d=runs[g,m];x=d[clock];y=quality(d,ref)
                ax.step(x,y,where="post",color=c,ls=s,lw=1.25)
                ax.plot(x[-1],y[-1],marker="o",ms=3,color=c,zorder=4)
                if x[-1]<horizon:ax.plot([x[-1],horizon],[y[-1],y[-1]],ls=":",lw=.95,color=c,alpha=.68)
            if ref is not None:ax.axhline(100,color=".65",lw=.6,ls="--")
            ax.set(title=g,xlabel=CLOCKS[clock],ylabel="Cut value" if ref is None else "Reference quality (%)",
                   xlim=(0,max(horizon,1e-9)))
            if ref is None:ax.ticklabel_format(axis="y",style="plain",useOffset=False)
            axis_scale(ax,np.array([0.,horizon]),clock)
            if clock in ("wall_ns","cpu_ns"):ax.set_xscale("symlog",linthresh=.01)
        legend(fig);endpage(pdf,fig,"Per-graph convergence | "+CLOCKS[clock],
            "One paired start per graph; circles mark terminal observations; dotted tails retain the incumbent, not new work.")
def benchmark(pdf,runs,good,refs,clock,out):
    grid=np.unique(np.concatenate([runs[g,k][clock] for g in good for k in METHODS]))
    a=np.array([[eval_step(runs[g,k][clock],quality(runs[g,k],refs[g]),grid) for k in METHODS] for g in good])
    for i,g in enumerate(good):
        for j,k in enumerate(METHODS):
            same(a[i,j,-1],quality(runs[g,k],refs[g])[-1])
    np.savez_compressed(out/("benchmark_"+clock+".npz"),x=grid,graphs=good,methods=METHODS,quality=a)
    fig,axs=subplots(2,2,(11.7,8.3))
    for i,(name,center) in enumerate([("Graph-equal mean",a.mean(0)),("Median across graphs",np.median(a,axis=0))]):
        for j in range(2):
            ax=axs[i,j]
            for k,(c,s) in enumerate(zip(COLORS,STYLES)):
                ax.step(grid,center[k],where="post",color=c,ls=s,lw=1.45)
            if j:axis_scale(ax,grid,clock)
            ax.axhline(100,color=".65",lw=.6,ls="--")
            ax.set(title=name+(" | symlog" if j else " | linear"),xlabel=CLOCKS[clock],ylabel="Reference quality (%)")
    legend(fig);endpage(pdf,fig,"Benchmark convergence | "+CLOCKS[clock],
        "14 reference-bearing graphs; adaptive excluded. Right-continuous recorded paths, final incumbent carried forward. No within-start bands.")
def terminal(pdf,rows,graphs,refs,good,runs,out):
    lookup={(r["graph"],r["method"]):r for r in rows}
    q=np.array([[100*lookup[g,k]["best_cut"]/refs[g] for k in METHODS] for g in good])
    cuts=np.array([[lookup[g,k]["best_cut"] for k in METHODS] for g in graphs])
    seconds=np.array([[lookup[g,k]["wall_seconds"] for k in METHODS] for g in graphs])
    gains=np.array([[100*(lookup[g,k]["best_cut"]-lookup[g,k]["initial_cut"])/refs[g] for k in METHODS] for g in good])
    wins=(cuts==cuts.max(1,keepdims=True)).sum(0)
    strict=((cuts==cuts.max(1,keepdims=True)) & ((cuts==cuts.max(1,keepdims=True)).sum(1,keepdims=True)==1)).sum(0)
    summary=[dict(method=k,graphs=15,reference_graphs=14,starts=1,mean_quality=float(q[:,i].mean()),median_quality=float(np.median(q[:,i])),
        mean_gain_pp=float(gains[:,i].mean()),total_wall_seconds=float(seconds[:,i].sum()),median_wall_seconds=float(np.median(seconds[:,i])),
        graph_wins_including_ties=int(wins[i]),outright_wins=int(strict[i])) for i,k in enumerate(METHODS)]
    write_csv(out/"method_summary.csv",summary)
    fig,axs=subplots(2,2,(11.7,8.3))
    for ax,v,title,ylabel in zip(axs.flat,[q.mean(0)-100,np.median(q,axis=0)-100,gains.mean(0),seconds.sum(0)/60],
        ["Mean terminal quality above reference","Median terminal quality above reference","Mean gain from shared initial cut","Total recorded search time"],
        ["Percentage points","Percentage points","Percentage points","Minutes"]):
        ax.bar(NAMES,v,color=COLORS);ax.set(title=title,ylabel=ylabel);ax.tick_params(axis="x",rotation=25)
        for j,x in enumerate(v):ax.annotate(f"{x:.3f}" if "Minutes"!=ylabel else f"{x:.1f}",(j,x),xytext=(0,3),textcoords="offset points",ha="center",fontsize=8)
        ax.margins(y=.2)
    endpage(pdf,fig,"Terminal outcomes | 90 audited trajectories","Quality: 14 reference-bearing graphs. Timing: all 15 graphs. One start, unequal stopping budgets; descriptive only.")
    for i in range(0,len(good),7):
        gg=good[i:i+7];fig,axs=subplots(2,1,(11.7,8.3));x=np.arange(len(gg))
        for j,(m,c) in enumerate(zip(METHODS,COLORS)):
            axs[0,0].bar(x+(j-2.5)*.14,q[i:i+len(gg),j]-100,.14,color=c)
            axs[1,0].bar(x+(j-2.5)*.14,[lookup[g,m]["wall_seconds"] for g in gg],.14,color=c)
        for ax in axs.flat:ax.set(xticks=x,xticklabels=gg);ax.tick_params(axis="x",rotation=18)
        axs[0,0].set(ylabel="Reference excess (pp)",title="Terminal cut quality")
        axs[1,0].set(yscale="symlog",ylabel="Elapsed search (s)",title="Recorded search time")
        legend(fig);endpage(pdf,fig,"Graphwise terminal comparison","Adaptive is shown separately in convergence pages and the exact-cut table.")
    diff=q.mean(0)[:,None]-q.mean(0)[None,:];w=(cuts[:,:,None]>cuts[:,None,:]).sum(0)
    ties=(cuts[:,:,None]==cuts[:,None,:]).sum(0)
    pairs=[dict(method_a=a,method_b=b,mean_difference_pp=float(diff[i,j]),wins=int(w[i,j]),ties=int(ties[i,j]),losses=int(w[j,i]))
        for i,a in enumerate(METHODS) for j,b in enumerate(METHODS) if i!=j]
    write_csv(out/"paired_comparisons.csv",pairs)
    fig,axs=subplots(1,2,(11.7,6.8))
    for ax,a,title,cmap,fmt in [(axs[0,0],diff,"Mean quality: row minus column (pp)","RdBu_r",".3f"),(axs[0,1],w,"Graph wins / ties / losses","Blues","")]:
        lim=max(abs(a).max(),1e-9);im=ax.imshow(a,cmap=cmap,vmin=-lim if fmt else 0,vmax=lim)
        for i in range(6):
            for j in range(6):
                lab="-" if i==j else format(a[i,j],fmt) if fmt else f"{w[i,j]}/{ties[i,j]}/{w[j,i]}"
                ax.text(j,i,lab,ha="center",va="center",fontsize=8,color="white" if abs(a[i,j])>.63*lim else "black")
        ax.set(xticks=range(6),yticks=range(6),xticklabels=NAMES,yticklabels=NAMES,title=title);ax.tick_params(axis="x",rotation=40)
        fig.colorbar(im,ax=ax,shrink=.68)
    endpage(pdf,fig,"Paired graph comparisons","Quality differences use 14 graphs; win/tie/loss counts use all 15. No statistical significance claimed.")
    fig,axs=subplots(6,6,(12.0,12.0))
    fig.subplots_adjust(left=.09,right=.97,bottom=.09,top=.91,hspace=.24,wspace=.25)
    for i in range(6):
        for j in range(6):
            ax=axs[i,j]
            if i==j:ax.hist(q[:,i]-100,bins=7,color=COLORS[i],alpha=.85)
            else:
                a,b=q[:,j]-100,q[:,i]-100;lo=min(a.min(),b.min());hi=max(a.max(),b.max())
                ax.plot([lo,hi],[lo,hi],color=".5",lw=.7)
                for sel,c in [(b>a,COLORS[i]),(b<a,COLORS[j]),(b==a,".5")]:ax.scatter(a[sel],b[sel],s=13,color=c,alpha=.85)
            ax.tick_params(labelsize=7)
            if i==5:ax.set_xlabel(NAMES[j],fontsize=9)
            if j==0:ax.set_ylabel(NAMES[i],fontsize=9)
    endpage(pdf,fig,"Pairplot | terminal reference excess (percentage points)","14 matched graph points per scatter panel; color identifies winning method. Diagonal: marginal histograms.")
    fig,axs=subplots(2,2,(11.7,8.3))
    for j,k in enumerate(METHODS):
        for ax,v,label in [(axs[0,0],q[:,j]-100,"Reference excess (pp)"),(axs[0,1],gains[:,j],"Gain from initial cut (pp)"),(axs[1,0],seconds[:,j],"Elapsed search (s)"),(axs[1,1],np.array([lookup[g,k]["directions"] for g in graphs]),"Proposed directions")]:
            x=np.sort(v);ax.step(x,np.arange(1,len(x)+1)/len(x),where="post",color=COLORS[j],ls=STYLES[j]);ax.set(xlabel=label,ylabel="Empirical CDF")
    for ax in axs[1]:ax.set_xscale("symlog",linthresh=.01)
    legend(fig);endpage(pdf,fig,"Terminal distributions","Quality uses 14 graphs; elapsed time and effort use 15. Graphs, not random starts, form the empirical distributions.")
    fig,axs=subplots(1,2,(11.7,6.5))
    for j,k in enumerate(METHODS):
        t=[lookup[g,k]["wall_seconds"] for g in good]
        for ax,v,label in [(axs[0,0],q[:,j]-100,"Reference excess (pp)"),(axs[0,1],gains[:,j],"Gain from initial cut (pp)")]:
            ax.scatter(t,v,color=COLORS[j],s=25,alpha=.8);ax.set(xlabel="Elapsed search (s)",ylabel=label,xscale="symlog")
    legend(fig);endpage(pdf,fig,"Quality versus runtime","One observed trajectory per graph/method; different stopping horizons prevent an equal-budget interpretation.")
def tables(pdf,rows,graphs,refs,factors):
    lookup={(r["graph"],r["method"]):r for r in rows}
    fig,ax=plt.subplots(figsize=(11.7,8.3));ax.axis("off")
    cells=[]
    for g in graphs:
        v=[lookup[g,k]["best_cut"] for k in METHODS];cells.append([g,"-" if refs[g] is None else f"{refs[g]:,}",*[f"{int(x):,}" for x in v]])
    table=ax.table(cellText=cells,colLabels=["Graph","Reference",*NAMES],cellLoc="right",colLoc="right",loc="center",colWidths=[.18,.13]+[.115]*6)
    table.auto_set_font_size(False);table.set_fontsize(9);table.scale(1,1.65)
    for (i,j),c in table.get_celld().items():
        c.set_edgecolor(".85");c.set_linewidth(.5)
        if i==0:c.set_facecolor("#e8edf3");c.set_text_props(weight="bold")
        elif j>=2 and lookup[graphs[i-1],METHODS[j-2]]["best_cut"]==max(lookup[graphs[i-1],k]["best_cut"] for k in METHODS):c.set_facecolor("#e0eee3")
    endpage(pdf,fig,"Exact terminal cut values","Green cells mark the best observed cut (ties retained). Published references are not certified upper bounds.")
    fig,ax=plt.subplots(figsize=(11.7,8.3));ax.axis("off")
    cells=[[f["graph"],f["rank"],f["sweeps"],f'{f["solver_seconds"]:.1f}',"yes" if f["converged"] else "no",f'{f["objective"]:,.3f}',f'{f["gw_best"]:,}'] for f in factors]
    table=ax.table(cellText=cells,colLabels=["Graph","Rank","Sweeps","EVA seconds","Converged","EVA objective","GW best of 30"],cellLoc="right",colLoc="right",loc="center",colWidths=[.21,.08,.1,.13,.11,.18,.15])
    table.auto_set_font_size(False);table.set_fontsize(9);table.scale(1,1.55)
    for (i,j),c in table.get_celld().items():
        c.set_edgecolor(".85");c.set_linewidth(.5)
        if i==0:c.set_facecolor("#e8edf3");c.set_text_props(weight="bold")
    endpage(pdf,fig,"EVA optimization receipts | 17 completed solves","Completion is not convergence. The GW diagnostic uses a different 30-direction protocol from the six-method pilot. Low-rank objective is not an SDP bound.")
def main(src,out):
    out.mkdir(parents=True,exist_ok=True)
    m,rows,graphs,refs,good,runs,factors=load(src)
    write_csv(out/"per_trajectory.csv",rows);write_csv(out/"eva_receipts.csv",factors)
    with PdfPages(out/"dashboard.pdf",metadata={"Title":"Experiment058 | SNAP rank 100 | Six-method pilot","Author":"MaxKCut research project"}) as pdf:
        terminal(pdf,rows,graphs,refs,good,runs,out)
        for clock in CLOCKS:
            benchmark(pdf,runs,good,refs,clock,out);graph_pages(pdf,runs,graphs,refs,clock)
        tables(pdf,rows,graphs,refs,factors)
    (out/"manifest.json").write_text(json.dumps(dict(source_run=49432165957,source_manifest_sha256=sha(src/"six-method-pilot"/"manifest.json"),
        source_coverage_sha256=sha(src/"coverage.json"),script_sha256=sha(Path(__file__)),graphs=15,reference_graphs=14,rank=100,starts=1,trajectories=90,
        methods=list(METHODS),clocks=list(CLOCKS),stop_counts=dict(Counter(r["reason"] for r in rows)),eva_solves=17,
        eva_converged=sum(f["converged"] for f in factors),pdf_sha256=sha(out/"dashboard.pdf"),python=platform.python_version(),
        numpy=np.__version__,matplotlib=matplotlib.__version__,limitations="Pilot only; no within-graph replication, no equal-budget claim; missing adaptive reference."),indent=2)+"\n")
    print("PASS: SHA-256, frozen factor identity, 90 paths, 17 receipts, terminal/clock/effort reconciliation",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();main(a.source,a.output)
