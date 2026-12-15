"""E056 10M fixed-cohort report, no unsupported extrapolation."""
import argparse,csv,json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pypdf import PdfWriter
from experiment056_report import weights,write,plot
LIMIT=10_000_000
SUBSET=("G1","G11","G22","G32","G43","G48","G55","G60","G67","G81")
METHODS=("gw","parallel-sweep32","parallel-sweep96")
NAMES=("GW","HSParallel32","HSBatches96")
COLORS=("#4477AA","#AA8800","#66AACC")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvread(p):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def main(root,out):
    out.mkdir(parents=True,exist_ok=True);(out/"figures").mkdir(exist_ok=True)
    rows=[];hits=[];paths={};cohorts={};backends=[]
    for p in sorted(root.rglob("manifest.json")):
        m=json.loads(p.read_text());i=m["identity"];d=p.parent;g=i["graph"];method=i["method"]
        assert i["machine"].upper()=="PCAG103A-15" and i["direction_cap"]==LIMIT
        assert sha(d/"trajectories.npz")==m["paths_sha256"] and sha(d/"per_start.csv")==m["summary_sha256"] and sha(d/"backend.json")==m["backend_sha256"]
        rr=csvread(d/"per_start.csv");assert len(rr)==m["completed_starts"]
        assert all(int(r["directions"])==LIMIT and r["graph"]==g and r["method"]==method for r in rr)
        if method=="gw":
            assert sha(d/"gw_targets.csv")==m["targets_sha256"];hits.extend(csvread(d/"gw_targets.csv"))
        z=json.loads((d/"backend.json").read_text());backends.append(dict(graph=g,method=method,backend=z["backend"],batch=z["batch"],hardware=json.dumps(z["hardware"]),rejected=json.dumps(z.get("rejected_or_unavailable",{}))))
        with np.load(d/"trajectories.npz",allow_pickle=False) as f:
            for r in rr:
                s=int(r["start"]);k=f"{s:02d}_{method}";a=f[k+"_events"];b=f[k+"_records"]
                assert a[-1,1]==LIMIT and b[-1,-1]==float(r["best"])
                assert (g,method,s) not in paths;paths[g,method,s]=(a,b,r)
        rows.extend(rr);cohorts[g,method]=len(rr)
    assert rows
    write(out/"per_start.csv",rows);write(out/"gw_targets.csv",hits);write(out/"backends.csv",backends)
    full=sorted([g for g,m in cohorts if m=="gw" and cohorts[g,m]==30],key=lambda g:int(g[1:]))
    matched=[g for g in SUBSET if all(cohorts.get((g,m),0)>=3 for m in METHODS)]
    pages=[];curves=[]
    for scope,graphs,methods,starts in (("full-gw",full,("gw",),30),("matched-parallel",matched,METHODS,3)):
        if not graphs:continue
        for axis,col in (("directions",1),("seconds",3),("partitions",2)):
            end=max(paths[g,m,s][0][-1,col] for g in graphs for m in methods for s in range(1,starts+1))
            grid=np.unique(np.r_[0.,np.geomspace(1 if axis!="seconds" else .0001,end,201),[10**k for k in range(8) if axis=="directions"]])
            def eval(a,b,r):
                ix=np.searchsorted(b[:,col],grid,side="right")-1;ix[grid==0]=0
                v=100*b[ix,-1]/float(r["reference"]);v[grid>a[-1,col]]=np.nan;return v
            q=np.array([[[eval(*paths[g,m,s]) for s in range(1,starts+1)] for m in methods] for g in graphs])
            for stat in ("mean","median"):
                vals=np.mean(q,axis=2) if stat=="mean" else np.median(q,axis=2)
                bw=weights(len(graphs),10000,5601)
                fig,ax=plt.subplots(figsize=(10,6),layout="constrained")
                for k,m in enumerate(methods):
                    ok=np.isfinite(vals[:,k]).all(0);z=vals[:,k,ok];xx=grid[ok]
                    c=z.mean(0) if stat=="mean" else np.median(z,axis=0)
                    lo,hi=np.quantile(bw@z,[.025,.975],axis=0) if stat=="mean" else np.quantile(z,[.25,.75],axis=0)
                    idx=METHODS.index(m);ax.step(xx,c,where="post",color=COLORS[idx],label=NAMES[idx]);ax.fill_between(xx,lo,hi,step="post",alpha=.15,color=COLORS[idx])
                    curves.extend(dict(scope=scope,axis=axis,stat=stat,graph="ALL",method=m,budget=x,center=v,low=l,high=h,graphs=len(graphs),starts=starts) for x,v,l,h in zip(xx,c,lo,hi))
                ax.set(xscale="symlog",xlabel=axis,ylabel="Reference quality (%)",title=f"{scope}: {stat} | {len(graphs)} graphs x {starts} starts");ax.legend();plot(out,f"{scope}_{axis}_{stat}",fig,pages)
                for first in range(0,len(graphs),6):
                    fig,axs=plt.subplots(3,2,figsize=(11,9),layout="constrained")
                    for j,ax in enumerate(axs.flat):
                        i=first+j
                        if i>=len(graphs):ax.set_visible(False);continue
                        w=weights(starts,2000,5610+i)
                        for k,m in enumerate(methods):
                            z=q[i,k];ok=np.isfinite(z).all(0);z=z[:,ok];xx=grid[ok]
                            c=z.mean(0) if stat=="mean" else np.median(z,axis=0)
                            lo,hi=np.quantile(w@z,[.025,.975],axis=0) if stat=="mean" else np.quantile(z,[.25,.75],axis=0)
                            idx=METHODS.index(m);ax.step(xx,c,where="post",color=COLORS[idx],label=NAMES[idx]);ax.fill_between(xx,lo,hi,step="post",alpha=.12,color=COLORS[idx])
                            curves.extend(dict(scope=scope,axis=axis,stat=stat,graph=graphs[i],method=m,budget=x,center=v,low=l,high=h,graphs=1,starts=starts) for x,v,l,h in zip(xx,c,lo,hi))
                        ax.set(xscale="symlog",xlabel=axis,ylabel="Reference quality (%)",title=graphs[i])
                    handles,labs=axs.flat[0].get_legend_handles_labels();fig.legend(handles,labs,ncol=3,loc="outside lower center")
                    plot(out,f"{scope}_{axis}_{stat}_graphs_{first//6+1:02d}",fig,pages)
    write(out/"curves.csv",curves)
    att=[];fig,axs=plt.subplots(1,2,figsize=(12,5),layout="constrained")
    for ax,kind in zip(axs,("paired","best-of-30")):
        for method in ("random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96"):
            z=[r for r in hits if r["graph"] in full and r["target_method"]==method and r["target_kind"]==kind]
            if not z:continue
            x=[0]+[10**j for j in range(8)];v=[]
            for n in x:
                yes=sum(r["hit"]=="True" and int(r["first_direction"])<=n for r in z)
                v.append(yes/len(z));att.append(dict(target_method=method,target_kind=kind,directions=n,targets=len(z),matched=yes,fraction=yes/len(z)))
            ax.step(x,v,where="post",label=method)
        ax.set(xscale="symlog",xlabel="Independent GW normals",ylabel="Fraction matched",ylim=(0,1.02),title=kind+" E038 targets");ax.legend()
    if full:plot(out,"gw_equivalent_budget",fig,pages)
    else:plt.close(fig)
    write(out/"target_attainment.csv",att)
    summary=[]
    for (g,m),n in sorted(cohorts.items()):
        z=[r for r in rows if r["graph"]==g and r["method"]==m];v=[float(r["best"]) for r in z];t=[float(r["seconds"]) for r in z]
        summary.append(dict(graph=g,method=m,starts=n,mean_cut=np.mean(v),median_cut=np.median(v),best_cut=max(v),
            mean_quality=np.mean([float(r["quality"]) for r in z]),median_seconds=np.median(t),total_seconds=sum(t),backend=z[0]["backend"]))
    write(out/"per_graph.csv",summary)
    if matched:
        fig,ax=plt.subplots(figsize=(10,5),layout="constrained")
        for k,m in enumerate(METHODS):
            z=[paths[g,m,s][2] for g in matched for s in range(1,4)]
            ax.scatter([float(r["seconds"]) for r in z],[float(r["quality"]) for r in z],color=COLORS[k],label=NAMES[k])
        ax.set(xscale="log",xlabel="Active elapsed search seconds",ylabel="Reference quality (%)",title="Matched 10M-direction terminal comparisons");ax.legend();plot(out,"quality_time",fig,pages)
    if pages:
        w=PdfWriter()
        for p in pages:w.append(str(p))
        with (out/"Experiment056_Ten_Million_Dashboards.pdf").open("wb") as f:w.write(f)
        w.close()
    (out/"manifest.json").write_text(json.dumps(dict(stage="ten-million",complete=len(full)==71 and len(matched)==10,
       complete_gw_graphs=full,complete_matched_graphs=matched,trajectories=len(rows),directions=sum(int(r["directions"]) for r in rows),
       expected_trajectories=2190,expected_directions=21900000000,scope="GW 71x30; PHS32/PHS96 10x3 each; no elapsed cap",
       notes="Fixed cohorts; unfinished graphs excluded from complete-cohort curves; completed batch time; no extrapolation."),indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();main(a.artifacts,a.output)
