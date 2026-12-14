#!/usr/bin/env python3
"""Symmetric six-method reporting from the frozen compact trajectory archive.

No numerical optimization. Every trace is checked against its manifest and
patience-300 policy; all axes credit only completed attempts or batches.
"""
from pathlib import Path
from itertools import combinations
import csv
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "parallel"
OUT = ROOT / "generated"
FIG = ROOT / "figures"
OUT.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)
METHODS = ["gw", "kmeansnm", "random-sweep", "centroid-sweep",
           "parallel-sweep32", "parallel-sweep96"]
LABELS = ["GW", "KMeansNM", "HS", "CHS", "PHS32", "PHS96"]
from paper_palette import COLORS, STYLES
WIDTHS = dict(zip(METHODS, [1, 1, 1, 1, 32, 96]))
AXES = ["evaluations", "wall", "cpu", "rounds"]
AXLABELS = dict(evaluations="Completed directions or Lloyd assignments",
                wall="Elapsed search time (s)", cpu="Process CPU time (s)",
                rounds="Completed attempts or batches")

def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def write_csv(name, fields, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields)
        w.writerows(rows)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

summary = read_csv(DATA / "hs96_per_graph.csv")
graphs = list(dict.fromkeys(r["graph"] for r in summary))
assert len(graphs) == 71
policy = {(r["graph"], r["method"], int(r["start"])): r
          for r in read_csv(DATA / "hs96_per_start_policy.csv")
          if int(r["patience"]) == 300}
assert len(policy) == 71 * 30 * 6
traces = {}
maxima = dict.fromkeys(AXES, 0)
manifest_records = []
terminal = np.empty((6, 71, 30))
costs = {k: np.empty_like(terminal) for k in AXES}
initials = {}
for gi, g in enumerate(graphs):
    folder = DATA / "trajectories" / g
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    path = folder / "trajectories.npz"
    digest = sha(path)
    assert digest == manifest["trajectory_sha256"], (g, "SHA")
    assert manifest["complete"] and manifest["completed_starts"] == 30
    ident = manifest["identity"]
    assert ident["graph"] == g and ident["starts"] == 30 and ident["patience"] == 300
    manifest_records.append(dict(graph=g, trajectory_sha256=digest,
        factor_sha256=ident["factor_sha256"], machine=ident["machine"],
        threads=ident["threads"]))
    with np.load(path, allow_pickle=False) as z:
        assert len(z.files) == 30*6*5, (g,len(z.files))
        for mi,m in enumerate(METHODS):
            for si in range(30):
                p = policy[g,m,si+1]
                key = f"{si+1:02d}_{m}_"
                cut, best, wall, cpu, intervals = (
                    z[key+k] for k in ("cut","best","wall_ns","cpu_ns","intervals"))
                assert all(len(v)==len(cut) for v in (best,wall,cpu,intervals))
                assert len(cut) == int(p["stop"])+1
                np.testing.assert_allclose(best,np.maximum.accumulate(cut),rtol=0,atol=1e-7)
                assert np.isfinite(best).all() and np.all(np.diff(best)>=-1e-7)
                assert wall[0]==cpu[0]==0 and np.all(np.diff(wall)>=0) and np.all(np.diff(cpu)>=0)
                assert np.isclose(best[-1],float(p["cut"]),rtol=0,atol=1e-7)
                assert np.isclose(best[0],float(p["initial"]),rtol=0,atol=1e-7)
                assert np.isclose(wall[-1]/1e9,float(p["seconds"]),rtol=0,atol=1e-9)
                assert np.isclose(cpu[-1]/1e9,float(p["cpu_seconds"]),rtol=0,atol=1e-9)
                reference=float(p["reference"])
                assert reference>0
                initial=(float(best[0]),reference)
                assert initials.setdefault((g,si),initial)==initial
                q=100*best/reference
                assert np.isclose(q[-1],float(p["quality"]),rtol=0,atol=1e-8)
                rounds=np.arange(len(q),dtype=np.int64)
                evaluations=WIDTHS[m]*rounds
                if m!="kmeansnm":
                    assert evaluations[-1]==int(p["directions"])
                x=dict(evaluations=evaluations,wall=wall,cpu=cpu,rounds=rounds)
                for k in AXES:
                    maxima[k]=max(maxima[k],int(x[k][-1]))
                    costs[k][mi,gi,si]=x[k][-1]/(1e9 if k in ("wall","cpu") else 1)
                terminal[mi,gi,si]=q[-1]
                traces[mi,gi,si]=(q,x)
assert len(traces)==12780 and len(initials)==2130

# Same paired graph resamples as analyze_parallel.py.
state=3801
weights=np.zeros((10000,71),dtype=np.float64)
for b in range(len(weights)):
    for _ in graphs:
        state=(1664525*state+1013904223)%2**32
        weights[b,(state*71)//2**32]+=1/71

def bootstrap(v):
    return np.quantile(weights@v,[.025,.975],axis=0)

def tex_table(name, rows, columns, header):
    """Write a complete alignment, not a row fragment input inside tabular.

    LaTeX's file-input machinery can leave tokens before booktabs' \noalign
    when a row-only file ends just before \bottomrule in its caller.
    Keeping the entire alignment in one file avoids that boundary.
    """
    assert len(header) == len(columns)
    assert rows and all(len(row) == len(header) for row in rows)
    lines = [r"\begin{tabular}{" + columns + "}", r"\toprule",
             " & ".join(header) + r" \\", r"\midrule"]
    lines.extend(" & ".join(map(str, row)) + r" \\" for row in rows)
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    (OUT/name).write_text("\n".join(lines) + "\n", encoding="utf-8")


gmean=terminal.mean(axis=2)
gmedian=np.median(terminal,axis=2)
mean=gmean.mean(axis=1)
median=np.median(gmedian,axis=1)
best=terminal.max(axis=2).mean(axis=1)
ci=bootstrap(gmean.T).T
for mi,m in enumerate(METHODS):
    archived={r["graph"]:float(r["mean_quality"]) for r in summary if r["method"]==m}
    np.testing.assert_allclose(gmean[mi],[archived[g] for g in graphs],rtol=0,atol=1e-8)

medcost={k:np.median(np.median(v,axis=2),axis=1) for k,v in costs.items()}
quality_rows=[]
resource_rows=[]
for i,m in enumerate(METHODS):
    quality_rows.append([LABELS[i],f"{mean[i]:.3f}",f"[{ci[i,0]:.3f}, {ci[i,1]:.3f}]",
                         f"{median[i]:.3f}",f"{best[i]:.3f}"])
    resource_rows.append([LABELS[i],f"{medcost['rounds'][i]:.1f}",
        f"{medcost['evaluations'][i]:.1f}",f"{medcost['wall'][i]:.6f}",
        f"{medcost['cpu'][i]:.6f}"])
tex_table("six-quality.tex", quality_rows, "lrrrr",
          ["Method", "Mean", r"95\% CI", "Median", "Best"])
tex_table("six-resources.tex", resource_rows, "lrrrr",
          ["Method", "Rounds", "Evaluations", "Wall", "CPU"])
write_csv("six-quality.csv",["method","mean","ci95","median","best30"],quality_rows)
write_csv("six-resources.csv",["method","rounds","evaluations","wall_s","cpu_s"],resource_rows)

pair_rows=[]
pair_numeric=[]
for i,j in combinations(range(6),2):
    # Fixed method order; positive means second method is better.
    d=gmean[j]-gmean[i]
    lo,hi=bootstrap(d)
    w,t,l=(int(np.sum(d>1e-9)),int(np.sum(np.abs(d)<=1e-9)),int(np.sum(d< -1e-9)))
    pair_rows.append([LABELS[i],LABELS[j],f"{d.mean():+.3f}",f"[{lo:+.3f}, {hi:+.3f}]",f"{w}/{t}/{l}"])
    pair_numeric.append([LABELS[i],LABELS[j],d.mean(),lo,hi,w,t,l])
assert len(pair_rows)==15
tex_table("six-pairs.tex", pair_rows, "llrrr",
          ["Method A", "Method B", "B minus A", r"95\% CI", "W/T/L"])
write_csv("six-pairs.csv",["A","B","B_minus_A_pp","ci_low","ci_high","B_wins","ties","B_losses"],pair_numeric)

plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix",
    "font.size":10.5,"axes.labelsize":11,"legend.fontsize":9,"pdf.fonttype":42,
    "axes.spines.top":False,"axes.spines.right":False})
def save(fig,name):
    fig.savefig(FIG/(name+".pdf"),bbox_inches="tight")
    fig.savefig(FIG/(name+".png"),dpi=160,bbox_inches="tight")
    plt.close(fig)

# Clock coordinates are integer nanoseconds to avoid rounding boundary errors.
# For each axis use a common grid including zero, all selected budget points,
# and the longest observed trace. At zero credit only the common initial cut.
grids={}
curves={}
for axis in AXES:
    M=maxima[axis]
    if axis in ("wall","cpu"):
        budgets=np.array([100000,1000000,10000000,100000000,1000000000,
                          10000000000,100000000000,1000000000000],dtype=np.int64)
        minimum=1
    else:
        budgets=np.array([1,10,32,96,100,300,1000,3000,10000,30000,100000],dtype=np.int64)
        minimum=1
    grid=np.unique(np.r_[0,np.rint(np.geomspace(minimum,M,401)).astype(np.int64),
                        budgets[budgets<=M],M])
    grids[axis]=grid
    graphmean=np.empty((6,71,len(grid)))
    graphmed=np.empty_like(graphmean)
    for mi in range(6):
        for gi in range(71):
            paths=[]
            for si in range(30):
                q,x=traces[mi,gi,si]
                idx=np.searchsorted(x[axis],grid,side="right")-1
                idx[0]=0
                paths.append(q[idx])
            graphmean[mi,gi]=np.mean(paths,axis=0)
            graphmed[mi,gi]=np.median(paths,axis=0)
    center=graphmean.mean(axis=1)
    medcenter=np.median(graphmed,axis=1)
    np.testing.assert_allclose(center[:,-1],mean,atol=1e-9)
    np.testing.assert_allclose(medcenter[:,-1],median,atol=1e-9)
    np.testing.assert_allclose(center[:,0],np.repeat(center[0,0],6),atol=1e-9)
    lohi=np.array([bootstrap(graphmean[i]) for i in range(6)])
    iqr=np.quantile(graphmed,[.25,.75],axis=1).transpose(1,0,2)
    scale=1e9 if axis in ("wall","cpu") else 1
    x=grid/scale
    curves[axis]=center
    np.savez_compressed(OUT/(axis+"-curves.npz"),grid=grid,graphmean=graphmean,
        graphmedian=graphmed,mean=center,mean_ci=lohi,median=medcenter,iqr=iqr,
        methods=np.array(METHODS),graphs=np.array(graphs))
    for stat,c,bands in [("mean",center,lohi),("median",medcenter,iqr)]:
        if axis == "evaluations":
            from plot_evaluation_dashboards import plot_dashboard
            plot_dashboard(x, c, bands, stat, FIG)
            continue
        if stat == "median":
            from median_dispersion import bands as empirical_bands, draw, legend_handles, export_npz
            b=empirical_bands(graphmed,c,bands)
            fig,ax=plt.subplots(figsize=(7.2,4.0))
            fig.subplots_adjust(left=.12,right=.98,top=.96,bottom=.31)
            draw(ax,x,c,b,COLORS,LABELS)
            ax.set_xscale("symlog",linthresh=(.001 if axis in ("wall","cpu") else 1))
            ax.set(xlim=(0,x[-1]),xlabel=AXLABELS[axis],ylabel="Median reference quality (%)")
            handles,labels=ax.get_legend_handles_labels()
            fig.legend(handles,labels,ncol=6,loc="lower center",bbox_to_anchor=(.5,.105),frameon=False,fontsize=9)
            fig.legend(handles=legend_handles(),loc="lower center",bbox_to_anchor=(.5,.01),ncol=4,frameon=False,fontsize=9,title="Empirical percentile intervals")
            ax.grid(False)
            export_npz(OUT/(axis+"-median-dispersion.npz"),x,c,b)
            save(fig,"six-"+axis+"-"+stat)
            continue
        fig,ax=plt.subplots(figsize=(7.2,3.5),layout="constrained")
        for i,label in enumerate(LABELS):
            ax.fill_between(x,bands[i,0],bands[i,1],step="post",color=COLORS[i],alpha=.10,linewidth=0)
            ax.step(x,c[i],where="post",color=COLORS[i],lw=1.5,label=label,
                    linestyle=STYLES[i], marker=None)
        ax.set_xscale("symlog",linthresh=(.001 if axis in ("wall","cpu") else 1))
        ax.set_xlim(0,x[-1])
        ax.set_xlabel(AXLABELS[axis])
        ax.set_ylabel(("Mean" if stat=="mean" else "Median")+" reference quality (%)")
        ax.legend(ncol=3,loc="lower right",frameon=False)
        ax.grid(False)
        save(fig,"six-"+axis+"-"+stat)

    # Export every plotting point, including confidence/dispersion bands.
    write_csv(axis+"-curves.csv",["coordinate","method","mean","ci_low","ci_high",
        "median","iqr_low","iqr_high"],
        ((x[k],LABELS[i],center[i,k],lohi[i,0,k],lohi[i,1,k],medcenter[i,k],
          iqr[i,0,k],iqr[i,1,k]) for k in range(len(x)) for i in range(6)))

budget_rows=[]
for axis,points in [("evaluations",[1,10,32,96,100,300,1000,3000,10000,30000]),
                    ("wall",[.001,.01,.1,1,10,100]),
                    ("cpu",[.01,.1,1,10,100])]:
    for p in points:
        v=round(p*1e9) if axis in ("wall","cpu") else p
        if v<=maxima[axis]:
            idx=np.searchsorted(grids[axis],v,side="right")-1
            assert grids[axis][idx]==v
            budget_rows.append([axis,f"{p:g}",*[f"{x:.3f}" for x in curves[axis][:,idx]]])
tex_table("six-budgets.tex", budget_rows, "llrrrrrr",
          ["Axis", "Budget", *LABELS])
write_csv("six-budgets.csv",["axis","budget",*LABELS],budget_rows)

fig,ax=plt.subplots(figsize=(6.4,3.7),layout="constrained")
offsets=[(7,6),(7,-12),(-12,-15),(-12,9),(7,10),(8,-10)]
for i,label in enumerate(LABELS):
    ax.scatter(medcost["wall"][i],mean[i],color=COLORS[i],s=42,zorder=3)
    ax.annotate(label,(medcost["wall"][i],mean[i]),xytext=offsets[i],
        textcoords="offset points",ha="right" if offsets[i][0]<0 else "left")
ax.set_xscale("log")
ax.set_xlim(min(medcost["wall"])*.55,max(medcost["wall"])*2.0)
ax.set_ylim(min(mean)-.25,max(mean)+.3)
ax.set_xlabel("Median elapsed search time (s)")
ax.set_ylabel("Terminal mean reference quality (%)")
ax.grid(False)
save(fig,"six-quality-cost")

# Symmetric matrix: row minus column, annotated signed mean percentage points.
matrix=mean[:,None]-mean[None,:]
fig,ax=plt.subplots(figsize=(5.5,4.8),layout="constrained")
lim=float(np.max(np.abs(matrix)))
im=ax.imshow(matrix,cmap="RdBu_r",vmin=-lim,vmax=lim)
ax.set_xticks(range(6),LABELS,rotation=30,ha="right")
ax.set_yticks(range(6),LABELS)
for i in range(6):
    for j in range(6):
        v=matrix[i,j]
        ax.text(j,i,f"{v:+.3f}" if i!=j else "--",ha="center",va="center",
            color="white" if abs(v)>.58*lim else "black",fontsize=9)
fig.colorbar(im,ax=ax,label="Row minus column (pp)",shrink=.8)
save(fig,"six-pairwise-gains")
(OUT/"provenance.json").write_text(json.dumps(dict(source_commit="082aa6f7c0db6e09329ff7c4197918b9d9532ef3",
    graphs=graphs,methods=METHODS,trajectories=len(traces),maxima=maxima,
    clocks="integer ns, right-continuous completed attempts; time zero initial only",
    bootstrap=dict(draws=10000,seed=3801,generator="32-bit LCG",paired=True),
    numpy=np.__version__,matplotlib=matplotlib.__version__,manifests=manifest_records),indent=2)+"\n")
print("PASS: 12,780 trajectories; all six methods; 15 contrasts; 4 axes; 10 vector figures.")
