"""E044: partial-aware rank comparisons from audited exact incumbent paths."""
import argparse,csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from experiment044_rank_comparison import CONFIG,ARMS,METHODS,expected_rank,read,digest
from experiment043_snap_report import weights,eval_path
NAMES=("GW","Hyperplane Sweep","K-MeansNM","Centroid-HS")
def write(p,rows):
    if not rows:return
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def load(root):
    cfg=read(CONFIG);data={};manifests=[]
    for p in sorted(root.glob("*/manifest.json")):
        m=read(p);manifests.append(m);g=m["graph"];arm=m["arm"]
        assert dict(graph=g,arm=arm,start=m["start"],end=m["end"]) in cfg["shards"]
        assert m["factor"]["rank"]==expected_rank(g,arm)
        assert {(r["start"],r["method"]) for r in m["records"]}=={(s,k) for s in range(m["start"],m["end"]) for k in METHODS}
        for r in m["records"]:
            k=(g,arm,r["method"],r["start"]);assert k not in data and r["graph"]==g and r["arm"]==arm
            assert r["eva_rank"]==m["factor"]["rank"] and r["factor_sha256"]==m["factor"]["factor_sha256"]
            assert digest(p.parent/r["path"])==r["sha256"]
            with np.load(p.parent/r["path"],allow_pickle=False) as z:d={key:z[key] for key in z.files}
            assert all(np.all(np.diff(x)>=0) for x in d.values())
            assert d["cut"][0]==r["initial_cut"] and d["cut"][-1]==r["best_cut"] and d["attempt"][-1]==r["attempts"]
            assert eval_path(d["cut"],d["wall_ns"],np.array([100_000_000_000]))[0]==r["cut100s"]
            assert eval_path(d["cut"],d["attempt"],np.array([1000]))[0]==r["cut1000"]
            data[k]=(r,d)
    assert len({json.dumps(m["identity"],sort_keys=True) for m in manifests})<=1
    complete=[]
    for g in cfg["graphs"]:
        name=g["name"]
        for arm in ARMS:
            if all((name,arm,k,s) in data for k in METHODS for s in range(48)):
                for s in range(48):assert len({data[name,arm,k,s][0]["initial_cut"] for k in METHODS})==1
                assert len({data[name,arm,k,s][0]["factor_sha256"] for k in METHODS for s in range(48)})==1
                complete.append((name,arm))
    return data,manifests,complete
def main(root,out):
    out.mkdir(parents=True,exist_ok=True);data,manifests,complete=load(root)
    names=[g["name"] for g in read(CONFIG)["graphs"]];all_arms=[(g,a) for g in names for a in ARMS]
    (out/"coverage.json").write_text(json.dumps(dict(complete=complete,missing=[x for x in all_arms if x not in complete],completed_trajectories=len(data),expected_trajectories=2880),indent=2),encoding="utf8")
    (out/"vm_manifest.json").write_text(json.dumps(manifests,indent=2),encoding="utf8")
    write(out/"per_start.csv",[r for r,d in data.values()])
    if not complete:return
    summary=[]
    for g,a in complete:
        for k in METHODS:
            rr=[data[g,a,k,s][0] for s in range(48)]
            for metric in ("best_cut","cut100s","cut1000"):
                x=np.array([r[metric] for r in rr]);bw=weights(48,2000,4401);lo,hi=np.quantile(bw@x,[.025,.975])
                summary.append(dict(graph=g,arm=a,rank=rr[0]["eva_rank"],method=k,metric=metric,reference=rr[0]["reference"],mean=x.mean(),mean_ci_low=lo,mean_ci_high=hi,median=np.median(x),q25=np.quantile(x,.25),q75=np.quantile(x,.75),best=x.max(),mean_wall_seconds=np.mean([r["wall_seconds"] for r in rr]),mean_cpu_seconds=np.mean([r["cpu_seconds"] for r in rr]),median_attempts=np.median([r["attempts"] for r in rr])))
    write(out/"per_graph.csv",summary)
    comparisons=[]
    for g in names:
        if not all((g,a) in complete for a in ARMS):continue
        for k in METHODS:
            for a in ARMS[1:]:
                for metric in ("best_cut","cut100s","cut1000"):
                    x=np.array([data[g,a,k,s][0][metric]-data[g,"rank25",k,s][0][metric] for s in range(48)])
                    lo,hi=np.quantile(weights(48,2000,4402)@x,[.025,.975])
                    comparisons.append(dict(graph=g,method=k,arm=a,metric=metric,mean_delta=x.mean(),ci_low=lo,ci_high=hi,median_delta=np.median(x),wins=int(sum(x>0)),ties=int(sum(x==0)),losses=int(sum(x<0))))
    write(out/"paired_rank_deltas.csv",comparisons)
    for axis,limit,scale in (("attempt",1000,1),("wall_ns",100,10**9),("cpu_ns",100,10**9)):
        grid=np.arange(1001) if axis=="attempt" else np.unique(np.r_[0,np.geomspace(.001,100,200),np.linspace(0,100,101)])
        for stat in ("mean","median"):
            with PdfPages(out/f"Experiment044_{axis}_{stat}.pdf") as pdf:
                for g in names:
                    available=[a for a in ARMS if (g,a) in complete]
                    if not available:continue
                    fig,axs=plt.subplots(2,2,figsize=(11.7,8.3),layout="constrained")
                    fig.suptitle(f"{g} | {stat} | {len(available)}/3 rank arms; 48 starts per arm")
                    for k,ax,title in zip(METHODS,axs.flat,NAMES):
                        for a in available:
                            ref=data[g,a,k,0][0]["reference"]
                            z=np.array([eval_path(data[g,a,k,s][1]["cut"],data[g,a,k,s][1][axis],grid*scale)*100/ref for s in range(48)])
                            if stat=="mean":center=z.mean(axis=0);lo,hi=np.quantile(weights(48,2000,4403)@z,[.025,.975],axis=0)
                            else:center=np.median(z,axis=0);lo,hi=np.quantile(z,[.25,.75],axis=0)
                            line,=ax.step(grid,center,where="post",label=f"{a} ({expected_rank(g,a)})")
                            ax.fill_between(grid,lo,hi,step="post",alpha=.15,color=line.get_color())
                        ax.axhline(100,color="black",ls="--",lw=.7);ax.set(title=title,xlabel=axis.replace("_ns"," seconds"),ylabel="% literature reference");ax.legend(fontsize=7);ax.grid(alpha=.2)
                    pdf.savefig(fig);plt.close(fig)
    import zipfile
    with zipfile.ZipFile(out/"compact_paths.zip","w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.glob("*/*")):
            if p.suffix in (".npz",".json"):z.write(p,p.relative_to(root).as_posix())
    print("Completed arms",complete,"audited published trajectories",len(data),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();main(a.artifacts,a.output)
