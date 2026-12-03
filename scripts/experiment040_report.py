"""E040 reporting only, from independently audited compact results."""
import argparse,csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from experiment037_report import style
def read(p):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def main(data,out):
    data=Path(data);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    figs=out/"figures";figs.mkdir(exist_ok=True)
    m=json.loads((data/"storage_manifest.json").read_text())
    rows=read(data/"per_graph.csv");records=read(data/"records.csv")
    assert m["graphs"]==len(rows)==71 and len(records)==m["records"]
    graphs=[r["graph"] for r in rows];assert len(set(graphs))==71
    initial=np.array([float(r["initial"]) for r in rows]);final=np.array([float(r["final"]) for r in rows]);ref=np.array([float(r["reference"]) for r in rows]);cert=np.array([r["certified"]=="True" for r in rows])
    qi=100*initial/ref;qf=100*final/ref;delta=qf-qi
    assert (final>=initial-1e-8).all() and (final[cert]<=ref[cert]+1e-8).all()
    improved=final>initial+1e-8;matched=np.abs(final-ref)<=1e-8;exceeded=final>ref+1e-8
    wall=float(m["search_wall_seconds"])
    summary=dict(graphs=71,requested_wall_seconds=m["requested_wall_seconds"],search_wall_seconds=wall,workers=m["workers"],initial_mean=float(qi.mean()),final_mean=float(qf.mean()),mean_gain_pp=float(delta.mean()),improved=int(improved.sum()),matched=int(matched.sum()),exceeded=int(exceeded.sum()),certified_solved=int((matched&cert).sum()),candidate_records=[dict(graph=g,reference=float(ref[k]),cut=float(final[k]),gain=float(final[k]-ref[k])) for k,g in enumerate(graphs) if exceeded[k]],graph_results=rows,new_eva_solves=0)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    def save(fig,name):
        fig.savefig(figs/(name+".pdf"),bbox_inches="tight",dpi=600);plt.close(fig)
    style();fig,axs=plt.subplots(3,1,figsize=(8,7),layout="constrained")
    for p,ax in enumerate(axs):
        ids=np.arange(p*24,min((p+1)*24,71));x=np.arange(len(ids))
        ax.bar(x-.18,qi[ids],width=.36,color="#4477AA",label="E039")
        ax.bar(x+.18,qf[ids],width=.36,color="#228833",label="E040")
        ax.axhline(100,ls=":",color=".3");ax.set_ylim(0,max(105,qf.max()+1));ax.set_ylabel("Reference attained (%)");ax.set_xticks(x,[graphs[i] for i in ids],rotation=90,fontsize=7)
    axs[0].legend(ncol=2,fontsize=9);save(fig,"best")
    style();fig,axs=plt.subplots(3,1,figsize=(8,7),layout="constrained")
    for p,ax in enumerate(axs):
        ids=np.arange(p*24,min((p+1)*24,71));x=np.arange(len(ids))
        ax.bar(x-.18,100-qi[ids],width=.36,color="#4477AA",label="E039")
        ax.bar(x+.18,100-qf[ids],width=.36,color="#228833",label="E040")
        ax.axhline(0,ls=":",color=".3");ax.set_ylabel("Reference gap (pp)");ax.set_xticks(x,[graphs[i] for i in ids],rotation=90,fontsize=7)
    axs[0].legend(ncol=2,fontsize=9);save(fig,"gap")
    style();fig,axs=plt.subplots(2,1,figsize=(8,5.5),layout="constrained")
    times=np.linspace(0,max(1,wall),481);curves=[]
    for g in graphs:
        rr=[r for r in records if r["graph"]==g];t=np.array([float(r["wall_seconds"]) for r in rr]);v=np.array([float(r["quality"]) for r in rr])
        assert len(rr)>0 and t[0]==0 and np.all(np.diff(t)>=0) and np.all(np.diff(v)>0)
        k=graphs.index(g);assert abs(v[0]-qi[k])<1e-8 and abs(v[-1]-qf[k])<1e-8
        curves.append(v[np.searchsorted(t,times,side="right")-1])
    c=np.array(curves);axs[0].plot(times/3600,c.mean(axis=0),color="#228833");axs[0].set(xlabel="Active search wall time (hours)",ylabel="Mean best quality (%)");axs[0].axhline(100,ls=":",color=".3")
    axs[1].step(times/3600,(c>=100-1e-8).sum(axis=0),where="post",label="Matched or exceeded")
    axs[1].step(times/3600,(c>100+1e-8).sum(axis=0),where="post",label="Exceeded")
    axs[1].set(xlabel="Active search wall time (hours)",ylabel="Graphs");axs[1].legend();save(fig,"convergence")
    style();fig,axs=plt.subplots(2,1,figsize=(8,5.5),layout="constrained")
    for p,ax in enumerate(axs):
        ids=np.arange(p*36,min((p+1)*36,71));x=np.arange(len(ids))
        ax.bar(x,[float(rows[i]["search_seconds"])/60 for i in ids],color=["#228833" if improved[i] else "#94A3B8" for i in ids])
        ax.set_ylabel("Search minutes");ax.set_xticks(x,[graphs[i] for i in ids],rotation=90,fontsize=7)
    save(fig,"allocation")
    s=summary
    (out/"findings.tex").write_text(f"The graph-equal mean best quality changed from {s['initial_mean']:.5f}\\% to {s['final_mean']:.5f}\\%, a gain of {s['mean_gain_pp']:.5f} percentage points. {s['improved']} graphs improved, {s['matched']} matched and {s['exceeded']} exceeded the frozen reference. {s['certified_solved']} certified optima were attained. Active search wall time was {wall/3600:.3f} hours.\n")
    tab=[r"\begin{tabular}{lrrr}",r"\toprule Graph & Reference & E040 cut & Excess\\\midrule"]
    for a in s["candidate_records"]:tab.append(a["graph"]+" & "+f"{a['reference']:g} & {a['cut']:g} & {a['gain']:g}"+r"\\")
    if not s["candidate_records"]:tab.append(r"\multicolumn{4}{c}{No archived reference exceeded.}\\")
    tab.append(r"\bottomrule\end{tabular}")
    (out/"records_table.tex").write_text("\n".join(tab)+"\n")
    (out/"README.md").write_text("Rebuild with latexmk -pdf main.tex. Compact audited per-graph data and record event table are included; full packed partitions and checkpoints remain on the named VM. Regenerate with scripts/experiment040_report.py --data <compact> --output <latex project>.\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",required=True);p.add_argument("--output",required=True);a=p.parse_args();main(a.data,a.output)
