"""E039 report: derive compact summaries and LaTeX figures from audited data."""
import argparse,csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from experiment037_report import style
ARMS=("none","greedy","pair","tabu","adaptive-perturb","relink","entropy-block","random-block")
AN=("None","1-flip","2-flip","Tabu","Adaptive perturb.","Path relinking","Entropy block","Random block")
METHODS=("gw","random-sweep","kmeansnm")
MN=("Repeated GW","Random sweep","KMeansNM")
COLORS=("#4477AA","#228833","#AA3377")
def main(data,out):
    data=Path(data);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    figs=out/"figures";figs.mkdir(exist_ok=True)
    manifest=json.loads((data/"storage_manifest.json").read_text())
    with (data/"per_start.csv").open(newline="",encoding="utf8") as f:rows=list(csv.DictReader(f))
    graphs=sorted({r["graph"] for r in rows},key=lambda g:int(g[1:]))
    pilot=sorted({r["graph"] for r in rows if r["initializer"]=="random-init"},key=lambda g:int(g[1:]))
    assert manifest["phase"]=="full" and len(graphs)==71 and len(pilot)==5 and len(rows)==manifest["rows"]==52320
    d={(r["graph"],r["initializer"],r["arm"],int(r["start"])):r for r in rows};assert len(d)==len(rows)
    def value(gs,ms,arms,field):
        return np.array([[[[float(d[g,m,a,s][field]) for s in range(1,31)] for a in arms] for m in ms] for g in gs])
    fin=value(graphs,METHODS,ARMS,"final");ini=value(graphs,METHODS,ARMS,"initial");ref=value(graphs,METHODS,ARMS,"reference")
    secs=value(graphs,METHODS,ARMS,"seconds")
    assert np.all(fin>=ini-1e-8) and np.all(ref>0)
    q=100*fin/ref;gain=100*(fin-ini)/ref
    assert np.allclose(ini,ini[:,:,0:1,:]) and np.allclose(q[:,:,0,:],100*ini[:,:,0,:]/ref[:,:,0,:])
    certified=np.array([d[g,"gw","none",1]["certified"]=="True" for g in graphs])
    assert np.all(q[certified]<=100+1e-8)
    best=q.max(axis=-1);means=q.mean(axis=-1)
    rng=np.random.default_rng(3902);boot=rng.integers(0,71,(10000,71))
    def contrast(delta):
        return dict(effect=float(delta.mean()),ci=np.quantile(delta[boot].mean(axis=1),[.025,.975]).tolist(),wins=int((delta>1e-8).sum()),ties=int((abs(delta)<=1e-8).sum()),losses=int((delta<-1e-8).sum()))
    summary={"graphs":71,"starts":30,"arms":list(ARMS),"initializers":list(METHODS),"rows":len(rows),"seconds_budget":manifest["budget_seconds"],"mean_quality":means.mean(axis=0).tolist(),"best_quality":best.mean(axis=0).tolist(),"mean_gain":gain.mean(axis=(0,3)).tolist(),"mean_seconds":secs.mean(axis=(0,3)).tolist(),"entropy_vs_random":[contrast(means[:,k,6]-means[:,k,7]) for k in range(3)],"sweep_vs_gw":[contrast(means[:,1,a]-means[:,0,a]) for a in range(8)],"best_reference_matches":(best>=100-1e-8).sum(axis=0).tolist(),"best_reference_exceeds":(best>100+1e-8).sum(axis=0).tolist(),"graph_names":graphs,"best_per_graph":best.tolist()}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    def save(fig,name):
        fig.savefig(figs/(name+".pdf"),bbox_inches="tight",dpi=600);plt.close(fig)
    style();fig,axs=plt.subplots(2,1,figsize=(8,6),layout="constrained");x=np.arange(8)
    for k,m in enumerate(MN):
        axs[0].bar(x+(k-1)*.25,means[:,k].mean(axis=0),width=.24,color=COLORS[k],label=m)
        axs[1].bar(x+(k-1)*.25,best[:,k].mean(axis=0),width=.24,color=COLORS[k])
    for ax,lab in zip(axs,("Mean-of-30 quality (%)","Best-of-30 quality (%)")):
        ax.set_xticks(x,AN,rotation=25,ha="right");ax.set_ylabel(lab);ax.axhline(100,color=".4",ls=":")
    axs[0].legend(ncol=3,fontsize=8);save(fig,"quality")
    style();fig,axs=plt.subplots(3,1,figsize=(8,7),layout="constrained")
    for p,ax in enumerate(axs):
        ids=np.arange(24*p,min(24*(p+1),71));x=np.arange(len(ids))
        for k,m in enumerate(MN):
            ax.bar(x+(k-1)*.25,best[ids,k,1:].max(axis=1),width=.24,color=COLORS[k],label=m)
            ax.scatter(x+(k-1)*.25,best[ids,k,0],marker="_",s=22,color="black",zorder=4)
        ax.axhline(100,color=".4",ls=":");ax.set_ylabel("Reference attained (%)");ax.set_xticks(x,[graphs[i] for i in ids],rotation=90,fontsize=7);ax.set_ylim(0,max(105,best.max()+2))
    axs[0].legend(ncol=3,fontsize=8);save(fig,"graph_best")
    style();fig,axs=plt.subplots(3,1,figsize=(8,6),layout="constrained")
    for k,ax in enumerate(axs):
        im=ax.imshow((best[:,k,:]-best[:,k,0:1]).T,aspect="auto",interpolation="nearest",cmap="viridis",vmin=0,vmax=max(.01,float((best-best[:,:,0:1]).max())))
        ax.set_yticks(range(8),AN,fontsize=7);ax.set_xticks(range(71),graphs,rotation=90,fontsize=5);ax.set_title(MN[k])
    fig.colorbar(im,ax=axs,label="Best-of-30 gain (pp)",shrink=.9);save(fig,"heatmap")
    style();fig,axs=plt.subplots(2,1,figsize=(8,5.8),layout="constrained")
    for k,m in enumerate(MN):
        delta=means[:,k,6]-means[:,k,7];axs[0].plot(np.arange(71),delta,".",color=COLORS[k],label=m,ms=4)
        axs[1].scatter(secs[:,k].mean(axis=(0,2))[1:],gain[:,k].mean(axis=(0,2))[1:],color=COLORS[k],label=m,s=22)
        for a in range(1,8):axs[1].annotate(str(a),(secs[:,k,a].mean(),gain[:,k,a].mean()),fontsize=7)
    axs[0].axhline(0,color=".4",ls=":");axs[0].set(ylabel="Entropy minus random (pp)");axs[0].set_xticks(range(71),graphs,rotation=90,fontsize=6);axs[0].legend(ncol=3,fontsize=8)
    axs[1].set(xlabel="Mean measured refinement seconds",ylabel="Mean gain (pp)");save(fig,"ablation")
    pf=value(pilot,METHODS+("random-init",),ARMS,"final");pr=value(pilot,METHODS+("random-init",),ARMS,"reference");pq=100*pf/pr
    style();fig,ax=plt.subplots(figsize=(8,3.5),layout="constrained")
    for k,m in enumerate(MN+("Random labels",)):ax.plot(range(8),pq[:,k].mean(axis=(0,2)),marker="o",label=m)
    ax.set_xticks(range(8),AN,rotation=25,ha="right");ax.set_ylabel("Mean quality on pilot (%)");ax.legend(ncol=2,fontsize=8);save(fig,"pilot")
    def fmt(v):return f"{v:.4f}"
    table=[r"\begin{tabular}{lrrr}",r"\toprule Method & GW & Sweep & KMeansNM\\\midrule"]
    for a,name in enumerate(AN):table.append(name+" & "+" & ".join(fmt(best[:,k,a].mean()) for k in range(3))+r"\\")
    table.append(r"\bottomrule\end{tabular}");(out/"best_table.tex").write_text("\n".join(table)+"\n")
    tab=[r"\begin{tabular}{lrrr}",r"\toprule Initializer & Mean (pp) & 95\% interval & W/T/L\\\midrule"]
    for k,name in enumerate(MN):
        v=summary["entropy_vs_random"][k];tab.append(name+" & "+fmt(v["effect"])+" & ["+fmt(v["ci"][0])+", "+fmt(v["ci"][1])+"] & "+f'{v["wins"]}/{v["ties"]}/{v["losses"]}'+r"\\")
    tab.append(r"\bottomrule\end{tabular}");(out/"entropy_table.tex").write_text("\n".join(tab)+"\n")
    idx=np.unravel_index(np.argmax(best.mean(axis=0)),(3,8))
    (out/"findings.tex").write_text(f"The highest observed graph-equal best-of-30 quality among the fixed arms was {best.mean(axis=0)[idx]:.4f}\\% ({MN[idx[0]]}, {AN[idx[1]]}). The archived sweep control attained {best[:,1,0].mean():.4f}\\%. This is an in-sample comparison, not an optimality or generalization guarantee.\n")
    (out/"README.md").write_text("Generated E039 report. Rebuild PDF with latexmk -pdf main.tex. To regenerate figures and tables use scripts/experiment039_report.py --data <VM full archive> --output <latex project>. Full per-start inputs are retained on the VM; summary.json provides compact numeric results.\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",required=True);p.add_argument("--output",required=True);a=p.parse_args();main(a.data,a.output)
