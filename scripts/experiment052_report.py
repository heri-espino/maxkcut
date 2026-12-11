"""Partial-aware E052 report. One-seed runs are descriptive and have no CI/IQR."""
import argparse,csv,json,zipfile
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from experiment047_eva import sha256_file
from experiment052_rounding import cfg

def write_csv(path,rows,fields):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def report(root,out,scope):
    settings=cfg();methods=settings["methods"];starts=settings["starts"]
    specs=[g for g in settings["graphs"] if scope=="all" or (scope=="pcag")==g["machine"].startswith("PCAG")]
    expected={g["name"]:g for g in specs}
    out.mkdir(parents=True,exist_ok=True)
    data={};rows=[]
    for file in sorted(root.rglob("manifest.json")):
        m=json.loads(file.read_text())
        if m["graph"] not in expected:raise ValueError("Unexpected graph")
        if m["identity"]["protocol"]!=settings["protocol"]:raise ValueError("Protocol mismatch")
        spec=expected[m["graph"]]
        for x in m["records"]:
            if x["graph"]!=spec["name"] or x["rank"]!=spec["rank"] or x["factor_sha256"]!=spec["factor_sha256"]:raise ValueError("Factor mismatch")
            k=(x["graph"],x["method"],x["start"])
            if k in data or x["method"] not in methods or not 0<=x["start"]<starts:raise ValueError("Duplicate/invalid trace")
            p=file.parent/x["path"]
            if sha256_file(p)!=x["sha256"]:raise ValueError("Trace checksum mismatch")
            with np.load(p,allow_pickle=False) as z:d={k:z[k] for k in z.files}
            assert d["cut"][0]==x["initial_cut"] and d["best"][-1]==x["best_cut"]
            assert np.array_equal(d["best"],np.maximum.accumulate(d["cut"]))
            assert d["directions"][-1]==x["directions"] and len(d["cut"])-1==x["rounds"]
            data[k]=(x,d);rows.append(x)
    complete=[g for g in expected if all((g,m,s) in data for m in methods for s in range(starts))]
    paired={g:[s for s in range(starts) if all((g,m,s) in data for m in methods)] for g in expected}
    for g,seeds in paired.items():
        for s in seeds:assert len({data[g,m,s][0]["initial_cut"] for m in methods})==1
    coverage=dict(scope=scope,expected_graphs=len(expected),complete_graphs=complete,missing_graphs=[g for g in expected if g not in complete],
                  paired_starts={g:len(s) for g,s in paired.items()},completed_trajectories=len(data),expected_trajectories=len(expected)*starts*len(methods),
                  inference="single_seed_descriptive_only_no_seed_variance_CI_or_IQR" if starts==1 else "paired_multi_seed",
                  full_study_graphs=15,missing_sdp=settings["missing_sdp"])
    (out/"coverage.json").write_text(json.dumps(coverage,indent=2)+"\n")
    fields=["graph","start","method","n","m","reference","rank","factor_sha256","initial_cut","best_cut","rounds","directions","intervals","wall_seconds","cpu_seconds","reason","path","sha256","raw_sha256"]
    write_csv(out/"per_start.csv",rows,fields)
    stats=[]
    for g,seeds in paired.items():
        if not seeds:continue
        for method in methods:
            rr=[data[g,method,s][0] for s in seeds];v=np.array([x["best_cut"] for x in rr]);t=np.array([x["wall_seconds"] for x in rr]);ref=rr[0]["reference"]
            if len(seeds)==1:ci_low=ci_high=q25=q75=None;basis="single_seed_descriptive_no_uncertainty"
            else:
                rng=np.random.default_rng(5200);boot=v[rng.integers(len(v),size=(2000,len(v)))].mean(axis=1)
                ci_low,ci_high=np.quantile(boot,[.025,.975]);q25,q75=np.quantile(v,[.25,.75]);basis="paired_seed_bootstrap_and_IQR"
            stats.append(dict(graph=g,method=method,paired_starts=len(seeds),summary_basis=basis,rank=rr[0]["rank"],reference=ref,
                              mean_cut=v.mean(),mean_ci_low=ci_low,mean_ci_high=ci_high,median_cut=np.median(v),q25=q25,q75=q75,best_cut=v.max(),
                              mean_wall_seconds=t.mean(),median_wall_seconds=np.median(t),mean_cpu_seconds=np.mean([x["cpu_seconds"] for x in rr]),
                              mean_rounds=np.mean([x["rounds"] for x in rr]),mean_directions=np.mean([x["directions"] for x in rr]),
                              reference_exceedances=int((v>ref).sum()) if ref else None))
    if stats:write_csv(out/"per_graph.csv",stats,list(stats[0]))
    names=["GW","HS","KMeansNM","CHS","Parallel HS (32)"];curves=[]
    if any(paired.values()):
        with PdfPages(out/"Experiment052_Rounding_Dashboards.pdf") as pdf:
            for g,seeds in paired.items():
                if not seeds:continue
                spec=expected[g];den=spec["reference"] or spec["m"]
                def clock(d,axis):return np.arange(len(d["best"])) if axis=="round" else d[axis]/(1e9 if axis.endswith("_ns") else 1)
                paths=[[data[g,m,s][1] for s in seeds] for m in methods]
                for axis in ("round","directions","wall_ns","cpu_ns"):
                    hi=max(float(clock(d,axis)[-1]) for ps in paths for d in ps);grid=np.unique(np.r_[0,np.linspace(0,hi,201)])
                    if len(seeds)==1:
                        f,ax=plt.subplots(figsize=(13,5.3),layout="constrained")
                        for k,ps in enumerate(paths):
                            d=ps[0];x=clock(d,axis);v=100*d["best"][np.maximum(0,np.searchsorted(x,grid,side="right")-1)]/den
                            ax.step(grid,v,where="post",label=names[k])
                            curves.extend(dict(graph=g,method=methods[k],axis=axis,stat="observed",x=float(q),center=float(c),lower=None,upper=None,paired_starts=1,denominator=den) for q,c in zip(grid,v))
                        ax.set(title="Single-seed observed trajectory (descriptive; no CI or IQR)",
                               xlabel={"round":"Completed rounds","directions":"Completed direction / centroid proposals","wall_ns":"Wall seconds","cpu_ns":"Process CPU seconds"}[axis],
                               ylabel="% published cut" if spec["reference"] else "% edge bound")
                        if spec["reference"]:ax.axhline(100,color="black",ls="--",lw=.8)
                        ax.grid(alpha=.25);ax.legend(fontsize=8)
                    else:
                        f,ax=plt.subplots(1,2,figsize=(13,5.3),layout="constrained")
                        rng=np.random.default_rng(5210);draws=rng.integers(len(seeds),size=(2000,len(seeds)))
                        for k,ps in enumerate(paths):
                            v=np.asarray([100*d["best"][np.maximum(0,np.searchsorted(clock(d,axis),grid,side="right")-1)]/den for d in ps])
                            mean=v.mean(axis=0);lo,up=np.quantile(v[draws].mean(axis=1),[.025,.975],axis=0)
                            med=np.median(v,axis=0);q1,q3=np.quantile(v,[.25,.75],axis=0)
                            for idx,center,lower,upper,stat in ((0,mean,lo,up,"mean"),(1,med,q1,q3,"median")):
                                ax[idx].step(grid,center,where="post",label=names[k]);ax[idx].fill_between(grid,lower,upper,step="post",alpha=.13)
                                curves.extend(dict(graph=g,method=methods[k],axis=axis,stat=stat,x=float(q),center=float(c),lower=float(l),upper=float(u),paired_starts=len(seeds),denominator=den) for q,c,l,u in zip(grid,center,lower,upper))
                        for j in range(2):
                            ax[j].set(title=("Mean with pointwise 95% bootstrap CI" if j==0 else "Median with IQR"),
                                      xlabel={"round":"Completed rounds","directions":"Completed direction / centroid proposals","wall_ns":"Wall seconds","cpu_ns":"Process CPU seconds"}[axis],
                                      ylabel="% published cut" if spec["reference"] else "% edge bound")
                            if spec["reference"]:ax[j].axhline(100,color="black",ls="--",lw=.8)
                            ax[j].grid(alpha=.25);ax[j].legend(fontsize=8)
                    f.suptitle(f"{g} | rank {spec['rank']} | {len(seeds)}/{starts} paired starts");pdf.savefig(f);plt.close(f)
        if curves:write_csv(out/"curves.csv",curves,list(curves[0]))
    with zipfile.ZipFile(out/"exact_scalar_traces.zip","w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix in (".json",".npz"):z.write(p,p.relative_to(root).as_posix())
    print(json.dumps(coverage),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--scope",choices=["pcag","pcbi","all"],required=True);x=p.parse_args();report(x.artifacts,x.output,x.scope)
