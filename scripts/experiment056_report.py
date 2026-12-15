"""E056 report: no extrapolation beyond actual budgets; pointwise paired summaries."""
from __future__ import annotations
import argparse,csv,json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pypdf import PdfWriter
METHODS=("gw","kmeansnm","random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96")
NAMES=("GW","KMeansNM","HS","CHS","HSParallel32","HSBatches96")
COLORS=("#4477AA","#AA3377","#228833","#CC6677","#AA8800","#66AACC")
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.2,"pdf.fonttype":42})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvread(p):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def write(p,rows):
    if not rows:return
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def weights(n,count,seed):
    rng=np.random.default_rng(seed);return np.array([np.bincount(x,minlength=n) for x in rng.integers(n,size=(count,n))])/n
def evaluate(a,b,row,axis,x):
    # GW records contain exact internal sample indices. Parallel updates are
    # observable only on full batch completion; no partial batch credit.
    col={"directions":1,"partitions":2,"seconds":3}[axis]
    horizon=float(a[-1,col])
    if axis=="directions" and row["method"]=="kmeansnm":return np.full(len(x),np.nan)
    if axis=="directions" and row["stop"]=="direction_cap":horizon=float(row["direction_cap"])
    if axis=="seconds" and row["stop"]=="elapsed_cap":horizon=float(row["elapsed_cap_s"])
    natural=row["stop"]=="stable"
    ix=np.searchsorted(b[:,col],x,side="right")-1;ix[x==0]=0
    q=100*b[ix,-1]/float(row["reference"])
    if not natural:q[x>horizon]=np.nan
    return q
def plot(out,slug,fig,pages):
    p=out/"figures"/(slug+".pdf");fig.savefig(p,bbox_inches="tight");plt.close(fig);pages.append(p)
def main(root,out,stage,expected):
    out.mkdir(parents=True,exist_ok=True);(out/"figures").mkdir(exist_ok=True)
    rows=[];hits=[];paths={};cal=[];graphs=[];provenance=[]
    for p in sorted(root.rglob("manifest.json")):
        m=json.loads(p.read_text());i=m["identity"];g=i["graph"];d=p.parent
        assert m["complete"] and i["stage"]==stage and m["completed_starts"]==i["starts"]
        assert g not in graphs and i["machine"].upper()=="PCAG103A-15"
        assert sha(d/"trajectories.npz")==m["paths_sha256"] and sha(d/"per_start.csv")==m["summary_sha256"] and sha(d/"gw_targets.csv")==m["targets_sha256"]
        rr=csvread(d/"per_start.csv");hh=csvread(d/"gw_targets.csv")
        assert len(rr)==6*i["starts"] and len(hh)==8*i["starts"]
        with np.load(d/"trajectories.npz",allow_pickle=False) as z:
            for r in rr:
                key=f"{int(r['start']):02d}_{r['method']}";a=z[key+"_events"];b=z[key+"_records"]
                assert a[-1,-1]==float(r["best"]) and np.all(np.diff(b[:,-1])>0)
                paths[g,r["method"],int(r["start"])]=(a,b,r)
        graphs.append(g);rows.extend(rr);hits.extend(hh);provenance.append(i)
        cal.extend([dict(graph=g,**r) for r in json.loads((d/"calibration.json").read_text())["trials"]])
    assert len(graphs)>0
    graphs.sort(key=lambda g:int(g[1:]));assert len(graphs)==len(set(graphs))
    starts=int(provenance[0]["starts"]);limit=int(provenance[0]["direction_cap"])
    assert len(paths)==len(graphs)*starts*6
    write(out/"per_start.csv",rows);write(out/"gw_targets.csv",hits);write(out/"throughput.csv",cal)
    write(out/"source_provenance.csv",provenance)
    pages=[];curve=[]
    for axis in ("directions","seconds","partitions"):
        cap=limit if axis=="directions" else max(float(a[-1,{"seconds":3,"partitions":2}[axis]]) for a,b,r in paths.values())
        grid=np.unique(np.r_[0.,np.geomspace(1 if axis!="seconds" else 1e-4,max(1,cap),181),[10**k for k in range(9) if axis=="directions" and 10**k<=cap],cap])
        q=np.array([[[evaluate(*paths[g,m,s],axis,grid) for s in range(1,starts+1)] for m in METHODS] for g in graphs])
        # Only report graph statistics when every planned seed supports the point;
        # only report aggregate when every included graph supports it. No changing cohort.
        gm=np.mean(q,axis=2);gd=np.median(q,axis=2)
        bw=weights(len(graphs),10000,5601)
        for stat,gv in (("mean",gm),("median",gd)):
            fig,ax=plt.subplots(figsize=(10,5.8),layout="constrained")
            for k,m in enumerate(METHODS):
                valid=np.isfinite(gv[:,k]).all(axis=0)
                if not valid.any():continue
                z=gv[:,k,valid]
                if stat=="mean":center=z.mean(0);lo,hi=np.quantile(bw@z,[.025,.975],axis=0)
                else:center=np.median(z,axis=0);lo,hi=np.quantile(z,[.25,.75],axis=0)
                xx=grid[valid];ax.step(xx,center,where="post",color=COLORS[k],label=NAMES[k]);ax.fill_between(xx,lo,hi,step="post",alpha=.12,color=COLORS[k])
                for x,v,l,h in zip(xx,center,lo,hi):curve.append(dict(axis=axis,stat=stat,scope="benchmark",graph="ALL",method=m,budget=x,center=v,low=l,high=h,graphs=len(graphs),starts=starts))
            ax.set(xscale="symlog",xlabel={"directions":"Completed directions","seconds":"Elapsed search (s)","partitions":"Candidate cut intervals (with repetitions)"}[axis],ylabel="Reference quality (%)",title=f"{stage} | {stat} | "+("pointwise graph bootstrap 95% interval" if stat=="mean" else "IQR of graph medians"))
            ax.legend(ncol=3);plot(out,f"{axis}_{stat}_aggregate",fig,pages)
            for first in range(0,len(graphs),6):
                fig,axs=plt.subplots(3,2,figsize=(11,9),layout="constrained")
                for j,ax in enumerate(axs.flat):
                    i=first+j
                    if i>=len(graphs):ax.set_visible(False);continue
                    w=weights(starts,2000,5610+i)
                    for k,m in enumerate(METHODS):
                        z=q[i,k];valid=np.isfinite(z).all(axis=0)
                        if not valid.any():continue
                        z=z[:,valid];xx=grid[valid]
                        if stat=="mean":v=z.mean(0);lo,hi=np.quantile(w@z,[.025,.975],axis=0)
                        else:v=np.median(z,axis=0);lo,hi=np.quantile(z,[.25,.75],axis=0)
                        ax.step(xx,v,where="post",label=NAMES[k],color=COLORS[k]);ax.fill_between(xx,lo,hi,step="post",color=COLORS[k],alpha=.12)
                        for x,c,l,h in zip(xx,v,lo,hi):curve.append(dict(axis=axis,stat=stat,scope="graph",graph=graphs[i],method=m,budget=x,center=c,low=l,high=h,graphs=1,starts=starts))
                    ax.set(xscale="symlog",xlabel=axis,ylabel="Reference quality (%)",title=graphs[i])
                handles,labs=axs.flat[0].get_legend_handles_labels();fig.legend(handles,labs,ncol=3,loc="outside lower center")
                plot(out,f"{axis}_{stat}_graphs_{first//6+1:02d}",fig,pages)
    write(out/"curves.csv",curve)
    # Attainment lower/upper bounds with right censoring. Denominator remains fixed:
    # unknown censored cases never silently become failures.
    att=[];fig,axs=plt.subplots(1,2,figsize=(12,5),layout="constrained")
    for ax,kind in zip(axs,("paired","best-of-30")):
        for k,m in enumerate(METHODS):
            z=[r for r in hits if r["target_kind"]==kind and r["target_method"]==m]
            if not z:continue
            xs=np.array([0]+[10**p for p in range(9) if 10**p<=limit]);lo=[];hi=[]
            for n in xs:
                yes=sum(r["hit"]=="True" and int(r["first_direction"])<=n for r in z)
                unknown=sum(r["hit"]!="True" and int(r["censor_directions"])<n for r in z)
                l=yes/len(z);h=(yes+unknown)/len(z);lo.append(l);hi.append(h)
                att.append(dict(target_method=m,target_kind=kind,directions=n,targets=len(z),matched=yes,unknown=unknown,lower=l,upper=h))
            ax.step(xs,lo,where="post",label=NAMES[k],color=COLORS[k]);ax.fill_between(xs,lo,hi,step="post",alpha=.15,color=COLORS[k])
        ax.set(xscale="symlog",xlabel="Independent GW draws after common initial",ylabel="Fraction of fixed targets reached",ylim=(0,1.02),title=kind+" | censoring bounds")
        ax.legend()
    plot(out,"gw_equivalent_budget",fig,pages);write(out/"target_attainment.csv",att)
    # Marginal returns per decade from supported graph-equal mean curves.
    marginal=[];fig,ax=plt.subplots(figsize=(9,5),layout="constrained")
    for k,m in enumerate(METHODS):
        rr={int(r["budget"]):r["center"] for r in curve if r["scope"]=="benchmark" and r["axis"]=="directions" and r["stat"]=="mean" and r["method"]==m and r["budget"] in [10**j for j in range(9)]}
        xs=[];ys=[]
        for j in range(8):
            a,b=10**j,10**(j+1)
            if a in rr and b in rr:
                xs.append(b);ys.append(rr[b]-rr[a]);marginal.append(dict(method=m,from_budget=a,to_budget=b,gain_pp=rr[b]-rr[a]))
        if xs:ax.plot(xs,ys,"o-",label=NAMES[k],color=COLORS[k])
    ax.set(xscale="log",xlabel="Upper decade budget",ylabel="Marginal gain (percentage points)",title="Additional gain per 10-fold increase");ax.legend()
    plot(out,"marginal_returns",fig,pages);write(out/"marginal_returns.csv",marginal)
    fig,ax=plt.subplots(figsize=(9,5.5),layout="constrained")
    for k,m in enumerate(METHODS):
        rr=[r for r in rows if r["method"]==m];ax.scatter([float(r["seconds"]) for r in rr],[float(r["quality"]) for r in rr],s=20,alpha=.65,label=NAMES[k],color=COLORS[k])
    ax.set(xscale="log",xlabel="Actual total search seconds",ylabel="Terminal reference quality (%)",title="Observed quality–time trade-off (not common time budgets)");ax.legend(ncol=3)
    plot(out,"quality_time",fig,pages)
    w=PdfWriter()
    for p in pages:w.append(str(p))
    with (out/"Experiment056_Extended_Dashboards.pdf").open("wb") as f:w.write(f)
    w.close()
    (out/"manifest.json").write_text(json.dumps(dict(stage=stage,expected_graphs=expected,completed_graphs=graphs,complete=len(graphs)==expected,
        starts=starts,trajectories=len(rows),target_records=len(hits),source_commit=provenance[0]["source_commit"],
        graph_bootstrap=10000,start_bootstrap=2000,descriptive_pilot=stage=="calibration",
        notes="No extrapolation beyond measured support. GW target times credited at completed batch. Intervals count repeated candidates."),indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--stage",required=True);p.add_argument("--expected",type=int,required=True);a=p.parse_args();main(a.artifacts,a.output,a.stage,a.expected)
