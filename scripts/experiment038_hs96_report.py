"""Compact, partial-aware E038 HS96 comparison publication."""
import argparse,csv,json,shutil
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from experiment038_hs96 import METHODS,GRAPHS,sha,csvout
LABELS=dict(zip(METHODS,("GW","HS","CHS","KMeansNM","Parallel HS32","Parallel HS96")))
def main(root,out):
    out.mkdir(parents=True,exist_ok=True);rows=[];coverage={};data={}
    for p in sorted(root.rglob("manifest.json")):
        m=json.loads(p.read_text());g=m["identity"]["graph"];assert g in GRAPHS and g not in coverage
        src=p.parent;assert sha(src/"per_start_policy.csv")==m["policy_sha256"] and sha(src/"trajectories.npz")==m["trajectory_sha256"]
        rr=list(csv.DictReader((src/"per_start_policy.csv").open(newline="",encoding="utf8")))
        n=m["completed_starts"];assert len(rr)==n*6*9 and len({(r["start"],r["method"],r["patience"]) for r in rr})==len(rr)
        assert all(r["graph"]==g for r in rr)
        dest=out/"graphs"/g;dest.mkdir(parents=True,exist_ok=True)
        for f in ("manifest.json","per_start_policy.csv","trajectories.npz","eva.npz"):
            if (src/f).exists():shutil.copy2(src/f,dest/f)
        rows.extend(rr);coverage[g]=n
    if not rows:raise RuntimeError("No validated completed paired starts")
    csvout(out/"per_start_policy.csv",rows)
    final=[r for r in rows if int(r["patience"])==300];summary=[]
    for g in GRAPHS:
        if g not in coverage:continue
        for m in METHODS:
            q=[r for r in final if r["graph"]==g and r["method"]==m]
            assert len(q)==coverage[g]
            vals=np.array([float(r["cut"]) for r in q])
            summary.append(dict(graph=g,method=m,starts=len(q),mean=float(vals.mean()),median=float(np.median(vals)),best=float(vals.max()),mean_quality=float(np.mean([float(r["quality"]) for r in q])),median_seconds=float(np.median([float(r["seconds"]) for r in q])),median_cpu_seconds=float(np.median([float(r["cpu_seconds"]) for r in q])),median_directions=float(np.median([float(r["directions"]) for r in q])),cap_count=sum(r["reason"]=="cap" for r in q)))
    csvout(out/"per_graph.csv",summary)
    fig,ax=plt.subplots(figsize=(max(12,len(coverage)*0.45),6));gs=[g for g in GRAPHS if g in coverage];pos=np.arange(len(gs));width=.13
    for i,m in enumerate(METHODS):
        vals=[next(r["mean_quality"] for r in summary if r["graph"]==g and r["method"]==m) for g in gs]
        ax.bar(pos+(i-2.5)*width,vals,width,label=LABELS[m])
    ax.set_xticks(pos,gs,rotation=90 if len(gs)>20 else 0);ax.set_ylabel("Mean cut / archived reference (%)");ax.legend(ncol=3);fig.tight_layout();fig.savefig(out/"mean_quality.pdf");plt.close(fig)
    fig,ax=plt.subplots(figsize=(max(12,len(coverage)*0.45),6))
    for i,m in enumerate(METHODS):
        vals=[100*next(r["best"] for r in summary if r["graph"]==g and r["method"]==m)/float(next(r["reference"] for r in final if r["graph"]==g)) for g in gs]
        ax.bar(pos+(i-2.5)*width,vals,width,label=LABELS[m])
    ax.set_xticks(pos,gs,rotation=90 if len(gs)>20 else 0);ax.set_ylabel("Best observed cut / reference (%)");ax.legend(ncol=3);fig.tight_layout();fig.savefig(out/"best_of_30_or_available.pdf");plt.close(fig)
    comparisons=[]
    for g in gs:
        q={m:{int(r["start"]):float(r["cut"]) for r in final if r["graph"]==g and r["method"]==m} for m in METHODS}
        for m in METHODS[:-1]:
            d=np.array([q[METHODS[-1]][s]-q[m][s] for s in sorted(q[m])])
            rng=np.random.default_rng(2026);boot=rng.choice(d,size=(2000,len(d)),replace=True).mean(axis=1)
            comparisons.append(dict(graph=g,baseline=m,starts=len(d),mean_gain=float(d.mean()),median_gain=float(np.median(d)),ci_low=float(np.quantile(boot,.025)),ci_high=float(np.quantile(boot,.975)),wins=int((d>0).sum()),ties=int((d==0).sum()),losses=int((d<0).sum())))
    csvout(out/"paired_hs96.csv",comparisons)
    (out/"coverage.json").write_text(json.dumps(dict(expected_graphs=list(GRAPHS),expected_starts=30,completed=coverage,complete=len(coverage)==len(GRAPHS) and all(n==30 for n in coverage.values())),indent=2)+"\n")
    (out/"README.md").write_text("# Fresh-EVA full G-set six-method comparison\n\nSee coverage.json for completion; partial graphs are not full 30-start results. Each graph uses one newly solved common factor. Historical E038 factors are different identities unless independently verified. Batch patience is not equal-direction effort. Raw signed-cut audited paths are retained in the manifest's durable VM archive. Report includes paired per-graph bootstrap intervals, descriptive timing, and compact trajectories.\n",encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();main(a.artifacts,a.output)
