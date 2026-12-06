"""Build E048 dashboards from verified compact incumbent trajectories, never rerun search."""
import argparse,csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from experiment048_rounding import METHODS,read,digest,CONFIG
from experiment043_snap import recommended_rank
NAMES=("GW","Hyperplane Sweep","K-MeansNM","Centroid-HS")
COLORS=("C0","C1","C2","C3")
def write_csv(p,rows):
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def weights(n,d,seed):
    rng=np.random.default_rng(seed)
    return np.array([np.bincount(z,minlength=n)/n for z in rng.integers(n,size=(d,n))])
def eval_path(v,clock,grid):
    idx=np.searchsorted(clock,grid,side="right")-1
    idx[grid==0]=0
    return v[idx]
def load(root):
    cfg=read(CONFIG);graphs=[g["name"] for g in cfg["graphs"]];data={};rows=[];manifests=[]
    for p in sorted(root.rglob("manifest.json")):
        m=read(p);manifests.append(m);g=m["graph"]
        assert {"graph":g,"start":m["start"],"end":m["end"]} in cfg["shards"]
        spec=next(x for x in cfg["graphs"] if x["name"]==g)
        assert m["factor"]["rank"]==recommended_rank(spec["n"])
        assert m["factor"]["storage"]==spec["storage"]
        assert {(x["method"],x["start"]) for x in m["records"]}=={(k,s) for k in METHODS for s in range(m["start"],m["end"])}
        assert len(m["records"])==(m["end"]-m["start"])*4
        assert m["identity"]["protocol"]=="experiment048-recommended-rank-patience50-v1"
        for x in m["records"]:
            assert x["graph"]==g and x["eva_rank"]==m["factor"]["rank"]
            assert x["factor_sha256"]==m["factor"]["factor_sha256"]
            k=(g,x["method"],x["start"]);assert k not in data and digest(p.parent/x["path"])==x["sha256"]
            with np.load(p.parent/x["path"],allow_pickle=False) as z:d={key:z[key] for key in z.files}
            assert d["cut"][0]==x["initial_cut"] and d["cut"][-1]==x["best_cut"] and d["attempt"][-1]==x["attempts"]
            assert all(np.all(np.diff(d[z])>=0) for z in d)
            data[k]=(x,d);rows.append(x)
    assert len({json.dumps(m["identity"]["sources"],sort_keys=True) for m in manifests})<=1
    complete=[g for g in graphs if all((g,k,s) in data for k in METHODS for s in range(48))]
    for g in complete:
        assert len({data[g,k,s][0]["factor_sha256"] for k in METHODS for s in range(48)})==1
        for s in range(48):assert len({data[g,k,s][0]["initial_cut"] for k in METHODS})==1
    return complete,data,[x for x in rows if x["graph"] in complete],manifests
def page(pdf,title,lines):
    f=plt.figure(figsize=(11.7,8.3));f.text(.08,.94,title,size=18,weight="bold",va="top")
    f.text(.08,.86,"\n\n".join(lines),size=11,va="top",wrap=True);pdf.savefig(f);plt.close(f)
def draw(ax,grid,center,lo,hi,title,xlabel,ylabel):
    for k in range(4):
        ax.step(grid,center[k],where="post",color=COLORS[k],label=NAMES[k],lw=1.2)
        ax.fill_between(grid,lo[k],hi[k],step="post",color=COLORS[k],alpha=.13)
    ax.set(title=title,xlabel=xlabel,ylabel=ylabel);ax.grid(alpha=.25);ax.legend(fontsize=7,ncol=2)
def dashboard(out,graphs,data,axis,stat,name):
    grid=np.arange(2001) if axis=="attempt" else np.unique(np.r_[0,np.geomspace(.001,100,250),np.linspace(0,100,101)])
    scale=1 if axis=="attempt" else 1e9
    xlabel="Completed rounding iterations" if axis=="attempt" else ("Elapsed seconds" if axis=="wall_ns" else "Process CPU seconds")
    means=[];medians=[];valid=[];curves=[]
    with PdfPages(out/name) as pdf:
        page(pdf,"Experiment048 | "+stat+" convergence",[f"Coverage: {len(graphs)} of 15 graphs. Aggregate results apply only to the completed subset.","48 matched starts per graph; four methods; graph-specific recommended-rank shared EVA–Numba factor; no KL, ILS or discrete refinement.","Pointwise 95% bootstrap CI for means; IQR for medians. Per-graph denominators are published Table 3 cuts where validated by dimensions, otherwise edge count (adaptive, flagged). Aggregate literature ratio excludes adaptive. Stopped paths hold their incumbent. Joint minimums: 50 consecutive nonrecords, 100 elapsed seconds AND 2000 attempts. Stable/certified exceptions. Five float64 E043 and ten row-scaled int16 E047 factors; source EVA stopping status is retained, not assumed converged. Iterations and seconds are prefix views of the same trajectories.","The 100-second prefix credits completed attempts only. Time zero is the shared initial partition; EVA and warmup are excluded. CPU clock can be quantized. A literature ratio over 100% is a candidate exceedance, not a verified record."])
        for i,g in enumerate(graphs):
            ref=data[g,METHODS[0],0][0]["reference"];m=data[g,METHODS[0],0][0]["m"];den=ref or m
            v=np.array([[eval_path(d["cut"]*100/den,d[axis],grid*scale) for _,d in [data[g,k,s] for s in range(48)]] for k in METHODS])
            mean=v.mean(axis=1);med=np.median(v,axis=1);means.append(mean);medians.append(med);valid.append(ref is not None)
            if stat=="mean":
                bw=weights(48,2000,4100+i);bounds=np.array([np.quantile(bw@v[k],[.025,.975],axis=0) for k in range(4)]);center=mean;lo,hi=bounds[:,0],bounds[:,1]
            else:center=med;lo,hi=np.quantile(v,[.25,.75],axis=1)
            f,ax=plt.subplots(figsize=(11.7,8.3),layout="constrained");draw(ax,grid,center,lo,hi,f"{g} | rank {data[g,METHODS[0],0][0]['eva_rank']}",xlabel,"% literature cut" if ref else "% edge upper bound (reference unverified)")
            if ref:ax.axhline(100,color="black",ls="--",lw=.8)
            pdf.savefig(f);plt.close(f)
            for k in range(4):
                curves.extend(dict(graph=g,method=METHODS[k],axis=axis,stat=stat,x=float(x),center=float(a),lower=float(b),upper=float(c),denominator=den) for x,a,b,c in zip(grid,center[k],lo[k],hi[k]))
        if not any(valid):
            write_csv(out/(name.replace(".pdf",".csv")),curves);return
        means=np.asarray(means)[valid];medians=np.asarray(medians)[valid]
        if stat=="mean":
            bw=weights(len(means),10000,4141);center=means.mean(axis=0);bounds=np.array([np.quantile(bw@means[:,k],[.025,.975],axis=0) for k in range(4)]);lo,hi=bounds[:,0],bounds[:,1]
        else:center=np.median(medians,axis=0);lo,hi=np.quantile(medians,[.25,.75],axis=0)
        f,ax=plt.subplots(figsize=(11.7,8.3),layout="constrained");draw(ax,grid,center,lo,hi,"Graph-equal benchmark (verified Table 3 dimensions)",xlabel,"% literature cut");ax.axhline(100,color="black",ls="--",lw=.8);pdf.savefig(f);plt.close(f)
        for k in range(4):curves.extend(dict(graph="benchmark",method=METHODS[k],axis=axis,stat=stat,x=float(x),center=float(a),lower=float(b),upper=float(c),denominator="graph-specific") for x,a,b,c in zip(grid,center[k],lo[k],hi[k]))
    write_csv(out/(name.replace(".pdf",".csv")),curves)
def main(root,out):
    out.mkdir(parents=True,exist_ok=True);graphs,data,rows,manifests=load(root)
    cfg=read(CONFIG);expected=[g["name"] for g in cfg["graphs"]]
    coverage=dict(complete=graphs,missing=[g for g in expected if g not in graphs],expected_graphs=len(expected),completed_trajectories=len(rows),uploaded_trajectories=len(data),ranks=cfg["recommended_ranks"])
    (out/"coverage.json").write_text(json.dumps(coverage,indent=2),encoding="utf8")
    (out/"vm_manifest.json").write_text(json.dumps(manifests,indent=2),encoding="utf8")
    if not rows:
        print("No complete graphs; coverage only",flush=True);return
    write_csv(out/"per_start.csv",rows)
    factor_rows=[]
    for g in graphs:
        m=next(x["factor"] for x in manifests if x["graph"]==g)
        st=m.get("eva",{})
        factor_rows.append(dict(graph=g,rank=m["rank"],storage=m["storage"],sweeps=st.get("sweeps"),converged=st.get("converged"),max_angle=st.get("max_angle"),objective=st.get("objective"),elapsed_seconds=st.get("elapsed_seconds"),stop=m.get("stop"),factor_sha256=m["factor_sha256"]))
    write_csv(out/"eva_factors.csv",factor_rows)
    for axis,stat,name in [("attempt","mean","Experiment048_Dashboard_Appendix.pdf"),("attempt","median","Experiment048_Four_Method_Median_Dashboard.pdf"),("wall_ns","mean","Experiment048_seconds_mean_Dashboard.pdf"),("wall_ns","median","Experiment048_seconds_median_Dashboard.pdf"),("cpu_ns","mean","Experiment048_cpu_mean_Dashboard.pdf"),("cpu_ns","median","Experiment048_cpu_median_Dashboard.pdf")]:
        dashboard(out,graphs,data,axis,stat,name)
    summary=[]
    with PdfPages(out/"Experiment048_centroid_sweep_Trajectories.pdf") as pdf:
        for g in graphs:
            f,ax=plt.subplots(figsize=(11.7,8.3),layout="constrained")
            for s in range(48):
                r,d=data[g,"centroid-sweep",s];ax.step(d["attempt"],d["cut"],where="post",alpha=.35,lw=.6)
            ref=r["reference"]
            if ref:ax.axhline(ref,color="black",ls="--",label="Table 3 literature cut");ax.legend()
            ax.set(title=g+" | 48 Centroid-HS incumbent paths",xlabel="Iterations",ylabel="Cut weight");pdf.savefig(f);plt.close(f)
            for k in METHODS:
                rr=[data[g,k,s][0] for s in range(48)]
                v=np.array([r["best_cut"] for r in rr]);summary.append(dict(graph=g,method=k,eva_rank=rr[0]["eva_rank"],reference=ref,mean_cut=v.mean(),median_cut=np.median(v),q25=np.quantile(v,.25),q75=np.quantile(v,.75),best_cut=v.max(),mean_wall_seconds=np.mean([r["wall_seconds"] for r in rr]),median_wall_seconds=np.median([r["wall_seconds"] for r in rr]),mean_cpu_seconds=np.mean([r["cpu_seconds"] for r in rr]),median_iterations=np.median([r["attempts"] for r in rr]),mean_iterations=np.mean([r["attempts"] for r in rr]),reference_exceedances=sum(v>ref) if ref else "NA"))
    write_csv(out/"per_graph.csv",summary)
    # Preserve compact exact event paths separately from heavy VM files.
    import zipfile
    with zipfile.ZipFile(out/"compact_paths.zip","w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            if p.suffix in (".npz",".json"):z.write(p,p.relative_to(root).as_posix())
    print("Verified",len(rows),"trajectories; generated seven PDFs",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();main(a.artifacts,a.output)
