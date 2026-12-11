"""Report-only analysis of the immutable E038 HS96 compact archive."""
from pathlib import Path
import hashlib, json, csv
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)
M = ["gw","random-sweep","centroid-sweep","kmeansnm","parallel-sweep32","parallel-sweep96"]
L = ["GW","HS","CHS","KMeansNM","PHS32","PHS96"]
G = [f"G{i}" for i in range(1,11)]
B = [1,1,1,0,32,96]
COL = ["#526780","#2455a4","#7d4da4","#c18a33","#16877c","#a33d48"]
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":11,
                     "pdf.fonttype":42,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.grid":True,"grid.alpha":.23,"legend.frameon":False})
rng = np.random.default_rng(2026)
boot = rng.integers(0,10,(5000,10))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows, eva, traces = [], [], {}
for g in G:
    d = ROOT / "graphs" / g
    m = json.loads((d/"manifest.json").read_text())
    assert m["complete"] and m["completed_starts"] == 30
    assert m["identity"]["graph"] == g
    for f,k in [("per_start_policy.csv","policy_sha256"),("trajectories.npz","trajectory_sha256")]:
        assert sha(d/f) == m[k], (g,f)
    assert sha(d/"eva.npz") == m["identity"]["factor_sha256"]
    q = pd.read_csv(d/"per_start_policy.csv")
    assert len(q)==30*6*9 and not q.duplicated(["start","method","patience"]).any()
    rows.append(q)
    eva.append({"graph":g,**{k:m["eva"][k] for k in ("objective","sweeps","converged","max_angle","elapsed_seconds","compile_seconds")}})
    with np.load(d/"trajectories.npz",allow_pickle=False) as z:
        for i,method in enumerate(M):
            for s in range(1,31):
                key=f"{s:02d}_{method}_"
                v={k:z[key+k] for k in ("cut","best","wall_ns","cpu_ns","intervals")}
                f=q[(q.start==s)&(q.method==method)&(q.patience==300)].iloc[0]
                y=v["best"]
                assert len(y)==int(f.stop)+1 and np.allclose(y,np.maximum.accumulate(v["cut"]))
                assert np.isclose(y[-1],f.cut) and np.isclose(y[0],f.initial)
                assert np.isclose(v["wall_ns"][-1]/1e9,f.seconds)
                assert np.isclose(v["cpu_ns"][-1]/1e9,f.cpu_seconds)
                assert int(v["intervals"].sum())==int(f.intervals)
                assert all(np.all(np.diff(v[k])>=0) for k in ("wall_ns","cpu_ns","best"))
                for _,r in q[(q.start==s)&(q.method==method)].iterrows():
                    assert np.isclose(y[int(r.stop)],r.cut)
                traces[g,i,s]={"quality":100*y/f.reference,"wall":v["wall_ns"]/1e9,
                    "cpu":v["cpu_ns"]/1e9,"iteration":np.arange(len(y)),
                    "directions":B[i]*np.arange(len(y)),"intervals":np.cumsum(v["intervals"])-v["intervals"][0]}
    assert all(q[q.start==s].initial.nunique()==1 for s in range(1,31))
df=pd.concat(rows,ignore_index=True)
final=df[df.patience==300].copy()
assert len(final)==1800 and set(final.method)==set(M)
ev=pd.DataFrame(eva); ev.to_csv(HERE/"eva_summary.csv",index=False)
final.to_csv(HERE/"final_starts.csv",index=False)
def save(fig,name):
    fig.tight_layout()
    fig.savefig(FIG/(name+".pdf"),bbox_inches="tight")
    plt.close(fig)
def sampled(t,axis,grid):
    return t["quality"][np.maximum(0,np.searchsorted(t[axis],grid,side="right")-1)]
def legend(ax): ax.legend(ncol=3,fontsize=9,loc="lower right")
def matrix(axis,grid,i,glist=G):
    return np.array([[sampled(traces[g,i,s],axis,grid) for s in range(1,31)] for g in glist])
def band(a,kind):
    if kind=="mean":
        h=a.mean(axis=1)
        return h.mean(axis=0),*np.quantile(h[boot].mean(axis=1),[.025,.975],axis=0)
    h=np.median(a,axis=1)
    return np.median(h,axis=0),*np.quantile(h,[.25,.75],axis=0)
axis_specs=[("wall","Elapsed search time (s)"),("cpu","Process CPU time (s)"),
            ("iteration","Completed attempts / batches"),("directions","Evaluated directions"),
            ("intervals","Evaluated intervals (post-initial)")]
for axis,label in axis_specs:
    ids=[i for i in range(6) if not(axis=="directions" and i==3)]
    hi=max(traces[g,i,s][axis][-1] for g in G for i in ids for s in range(1,31))
    lo=min([x for g in G for i in ids for s in range(1,31) for x in traces[g,i,s][axis][1:2] if x>0] or [1])
    grid=np.r_[0,np.geomspace(lo,hi,180)]
    fig,axs=plt.subplots(1,2,figsize=(11,4.1),sharey=True)
    for i in ids:
        a=matrix(axis,grid,i)
        for ax,kind in zip(axs,("mean","median")):
            y,l,h=band(a,kind); ax.plot(grid,y,color=COL[i],label=L[i])
            ax.fill_between(grid,l,h,color=COL[i],alpha=.10)
    for ax,title in zip(axs,("Graph-equal mean / 95% graph bootstrap","Median of graph medians / graph IQR")):
        ax.set_xscale("symlog",linthresh=lo);ax.set_xlabel(label);ax.set_title(title,fontsize=10)
        legend(ax)
    axs[0].set_ylabel("Cut / archived reference (%)")
    save(fig,axis)
    if axis=="wall":
        # Retain exact sampling grid and graph-level means for independent reuse.
        out=[]
        for i in ids:
            a=matrix(axis,grid,i)
            for g,v in zip(G,a.mean(axis=1)):
                out.extend(dict(graph=g,method=M[i],seconds=t,mean_quality=y) for t,y in zip(grid,v))
        pd.DataFrame(out).to_csv(HERE/"wall_curves.csv",index=False)
for g in G:
    hi=max(traces[g,i,s]["wall"][-1] for i in range(6) for s in range(1,31))
    grid=np.r_[0,np.geomspace(1e-5,hi,180)]
    fig,axs=plt.subplots(1,2,figsize=(11,4.1),sharey=True)
    idx=rng.integers(0,30,(2000,30))
    for i in range(6):
        a=matrix("wall",grid,i,[g])[0]
        for ax,kind in zip(axs,("mean","median")):
            if kind=="mean": y=a.mean(axis=0);lo,up=np.quantile(a[idx].mean(axis=1),[.025,.975],axis=0)
            else: y=np.median(a,axis=0);lo,up=np.quantile(a,[.25,.75],axis=0)
            ax.plot(grid,y,label=L[i],color=COL[i]);ax.fill_between(grid,lo,up,color=COL[i],alpha=.13)
    for ax,title in zip(axs,("Mean / 95% start bootstrap","Median / start IQR")):
        ax.set_xscale("symlog",linthresh=1e-5);ax.set_xlabel("Elapsed search time (s)");ax.set_title(title);legend(ax)
    axs[0].set_ylabel("Cut / reference (%)")
    save(fig,g)
summary=final.groupby(["graph","method"]).agg(mean_quality=("quality","mean"),median_quality=("quality","median"),
    best_quality=("quality","max"),median_wall=("seconds","median"),median_cpu=("cpu_seconds","median"),
    median_dirs=("directions","median"),median_steps=("stop","median")).reset_index()
summary["throughput_proxy"]=summary.median_dirs/summary.median_wall
summary.to_csv(HERE/"graph_summary.csv",index=False)
avg=summary.groupby("method").mean(numeric_only=True).reindex(M)
fig,axs=plt.subplots(2,1,figsize=(10,6.4),sharex=True)
for i,m in enumerate(M):
    q=summary[summary.method==m].set_index("graph").loc[G]
    for ax,key in zip(axs,("mean_quality","best_quality")):
        ax.plot(G,q[key],marker="o",ms=3,label=L[i],color=COL[i])
for ax,title in zip(axs,("Mean of 30 starts","Best of 30 starts")):
    ax.axhline(100,color=".5",ls="--",lw=.8);ax.set_ylabel("Reference (%)");ax.set_title(title);legend(ax)
save(fig,"final_quality")
fig,axs=plt.subplots(1,2,figsize=(11,4))
axs[0].bar(L,avg.median_wall,color=COL);axs[0].set_yscale("log");axs[0].set_ylabel("Mean graph-median elapsed time (s)")
axs[1].bar([L[i] for i in (1,2,4,5)],avg.throughput_proxy.iloc[[1,2,4,5]],color=[COL[i] for i in (1,2,4,5)])
axs[1].set_ylabel("Mean graph-median ratio (directions/s)")
for ax in axs: ax.tick_params(axis="x",rotation=25)
save(fig,"timing")
fig,axs=plt.subplots(1,2,figsize=(11,4))
axs[0].bar(L,avg.median_cpu,color=COL);axs[0].set_ylabel("Mean graph-median process CPU (s)")
axs[1].bar(L,avg.median_steps,color=COL);axs[1].set_ylabel("Mean graph-median attempts / batches")
for ax in axs: ax.tick_params(axis="x",rotation=25)
save(fig,"cpu_steps")
pivot=final.pivot(index=["graph","start"],columns="method",values="quality")
diff=pivot[M[5]]-pivot[M[4]]
fig,ax=plt.subplots(figsize=(9,3.8))
for j,g in enumerate(G):
    a=diff.loc[g].to_numpy();ci=np.quantile(a[rng.integers(0,30,(5000,30))].mean(axis=1),[.025,.975]);mu=a.mean()
    ax.errorbar(j,mu,yerr=[[max(0,mu-ci[0])],[max(0,ci[1]-mu)]],fmt="o",color=COL[5],capsize=3)
ax.axhline(0,color=".4",lw=1);ax.set_xticks(range(10),G);ax.set_ylabel("PHS96 - PHS32 (percentage points)")
save(fig,"paired")
fig,axs=plt.subplots(1,2,figsize=(11,4))
sens=df.groupby(["graph","method","patience"]).agg(quality=("quality","mean"),seconds=("seconds","median")).reset_index()
sens.to_csv(HERE/"patience_summary.csv",index=False)
for i,m in enumerate(M):
    q=sens[sens.method==m].groupby("patience").mean(numeric_only=True)
    for ax,k in zip(axs,("quality","seconds")): ax.plot(q.index,q[k],marker="o",ms=3,color=COL[i],label=L[i])
for ax in axs: ax.set_xscale("log");ax.set_xlabel("Patience (attempts / batches)");legend(ax)
axs[0].set_ylabel("Graph-equal mean quality (%)");axs[1].set_ylabel("Mean graph-median elapsed (s)");axs[1].set_yscale("log")
save(fig,"patience")
# Graph-specific target = initial-to-reference fractional gap closed. Compare matched
# seed pairs, retaining non-hits in the reach fractions rather than imputing times.
targets=np.arange(.1,.91,.1);hits=[]
for frac in targets:
    for g in G:
        for s in range(1,31):
            a=traces[g,4,s];b=traces[g,5,s];target=a["quality"][0]+frac*(100-a["quality"][0])
            tt=[]
            for v in (a,b):
                k=np.searchsorted(v["quality"],target,side="left")
                tt.append(v["wall"][k] if k<len(v["wall"]) else np.nan)
            hits.append(dict(graph=g,start=s,fraction=frac,t32=tt[0],t96=tt[1]))
h=pd.DataFrame(hits);h.to_csv(HERE/"target_hits.csv",index=False)
fig,axs=plt.subplots(1,2,figsize=(11,4))
for k,i in [("t32",4),("t96",5)]:
    y=h.groupby("fraction")[k].apply(lambda x:x.notna().mean())
    axs[0].plot(y.index,y,marker="o",label=L[i],color=COL[i])
for x,q in h.groupby("fraction"):
    ratio=(q.t32/q.t96).replace([np.inf,-np.inf],np.nan).dropna()
    if len(ratio):
        a,b,c=np.quantile(ratio,[.25,.5,.75])
        axs[1].errorbar(x,b,yerr=[[b-a],[c-b]],fmt="o",color=COL[5],capsize=3)
        axs[1].annotate(str(len(ratio)),(x,c),xytext=(0,5),textcoords="offset points",fontsize=8,ha="center")
axs[0].set_ylabel("Fraction of starts reaching target");legend(axs[0])
axs[1].axhline(1,color=".5",ls="--");axs[1].set_ylabel("Paired time ratio T32 / T96 (IQR)")
for ax in axs: ax.set_xlabel("Fraction of initial-to-reference gap closed")
save(fig,"targets")
fig,axs=plt.subplots(1,2,figsize=(10,3.8))
axs[0].bar(G,ev.sweeps,color=COL[0]);axs[0].set_ylabel("EVA sweeps")
axs[1].bar(G,ev.elapsed_seconds,color=COL[0]);axs[1].set_ylabel("Recorded EVA elapsed (s)")
save(fig,"eva")
# Explicit fixed-time comparison: terminal values carried forward.
fixed=[]
for t in (.01,.05,.1,.25,.5,1,2,5):
    a=matrix("wall",np.array([t]),4).squeeze(-1)
    b=matrix("wall",np.array([t]),5).squeeze(-1)
    d=(b-a).mean(axis=1);ci=np.quantile(d[boot].mean(axis=1),[.025,.975])
    fixed.append(dict(seconds=t,mean32=a.mean(),mean96=b.mean(),gain=d.mean(),low=ci[0],high=ci[1]))
pd.DataFrame(fixed).to_csv(HERE/"fixed_time.csv",index=False)
def line(s):return s+" "+chr(92)*2+"\n"
def tab(rows):return "".join(line(" & ".join(map(str,r))) for r in rows)
(HERE/"summary_rows.tex").write_text(tab([[L[i],f"{r.mean_quality:.3f}",f"{r.best_quality:.3f}",f"{r.median_wall:.4f}",f"{r.median_cpu:.3f}",f"{r.throughput_proxy:.0f}" if i in (1,2,4,5) else "--"] for i,(_,r) in enumerate(avg.iterrows())]))
(HERE/"time_rows.tex").write_text(tab([[f"{r['seconds']:g}",f"{r['mean32']:.3f}",f"{r['mean96']:.3f}",f"{r['gain']:+.3f}",f"[{r['low']:+.3f}, {r['high']:+.3f}]"] for r in fixed]))
(HERE/"eva_rows.tex").write_text(tab([[r.graph,f"{r.objective:.3f}",r.sweeps,"yes" if r.converged else "no",f"{r.max_angle:.6f}",f"{r.elapsed_seconds:.3f}"] for r in ev.itertuples()]))
dd=diff.groupby("graph").mean().loc[G].to_numpy()
ci=np.quantile(dd[boot].mean(axis=1),[.025,.975])
(HERE/"findings.tex").write_text(
    f"At terminal patience 300, PHS96 reaches {avg.loc[M[5],'mean_quality']:.3f} percent of the archived reference versus "
    f"{avg.loc[M[4],'mean_quality']:.3f} percent for PHS32. The paired graph-equal difference is "
    f"{dd.mean():+.3f} percentage points (pointwise 95 percent graph-bootstrap interval "
    f"[{ci[0]:+.3f}, {ci[1]:+.3f}]); graph mean wins/ties/losses: {sum(dd>1e-10)}/{sum(abs(dd)<=1e-10)}/{sum(dd< -1e-10)}. "
    f"Across matched starts the corresponding counts are {sum(diff>1e-10)}/{sum(abs(diff)<=1e-10)}/{sum(diff< -1e-10)}. "
    f"PHS32 and PHS96 sweep throughput proxies are {avg.loc[M[4],'throughput_proxy'] / avg.loc[M[1],'throughput_proxy']:.2f} and "
    f"{avg.loc[M[5],'throughput_proxy'] / avg.loc[M[1],'throughput_proxy']:.2f} times serial HS. "
    f"The PHS96/PHS32 ratio is {avg.loc[M[5],'throughput_proxy']/avg.loc[M[4],'throughput_proxy']:.3f}; "
    f"terminal elapsed time ratio is {avg.loc[M[5],'median_wall']/avg.loc[M[4],'median_wall']:.3f}. "
    f"Cap stops: {sum(final.reason=='cap')}. EVA convergence flags: {sum(ev.converged)}/10. "
    "These are descriptive results for ten selected instances, conditional on one fresh factor per instance.\n")
print("PASS: verified compact archive, 1800 final trajectories, figures and generated tables")
