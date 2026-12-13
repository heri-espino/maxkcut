"""Report-only historical overlay: preserve E038 legacy curves and add three fresh-EVA arms."""
from __future__ import annotations
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
import pymupdf as fitz
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.transforms import Bbox
from experiment037_report import style,save,verify_page,labels,reference

LEGACY="12b80497bcfd3e2dbca482b746c610df5e45146b"
FRESH="082aa6f7c0db6e09329ff7c4197918b9d9532ef3"
GRAPHS=tuple(f"G{i}" for i in (*range(1,68),70,72,77,81))
METHODS=("gw","random-sweep","kmeansnm","centroid-sweep","parallel-sweep32","parallel-sweep96")
NAMES=("Repeated GW","Random sweep","KMeansNM","CHS","PHS32","PHS96")
COLORS=("#4477AA","#228833","#AA3377","#CC6677","#AA8800","#3399AA")
STYLES=("-","--","-.","-","--","-.")
MARKERS=("o","s","^","D","v","P")
def read(p):
    with p.open(newline="",encoding="utf8") as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,rows):
    with p.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def select(rows):
    out={}
    for r in rows:
        if int(r["patience"])==300:
            key=(r["graph"],r["method"],int(r["start"]))
            assert key not in out,key
            out[key]=r
    return out
def pad(q,end):
    return q[np.minimum(np.arange(end+1),len(q)-1)]
def load(old,fresh):
    summary=json.loads((old/"summary.json").read_text())
    assert summary["complete"] and summary["starts"]==30 and summary["graphs"]==71
    graphs=tuple(dict.fromkeys(r["graph"] for r in read(old/"per_graph_policy.csv")))
    assert graphs==GRAPHS
    original=select(read(old/"per_start_policy.csv"))
    assert len(original)==71*3*30
    with np.load(old/"curves.npz",allow_pickle=False) as z:
        legacy=np.stack([z[k] for k in ("mean","median","low","high")])
    assert legacy.shape==(4,71,3,summary["cap"]+1)
    assert np.isfinite(legacy).all()
    stops=np.zeros((71,6,30),dtype=int)
    refs=np.zeros(71)
    fresh_runs={};prov=[]
    for i,g in enumerate(graphs):
        refs_i=[]
        for k,m in enumerate(METHODS[:3]):
            rr=[original[g,m,s] for s in range(1,31)]
            q=np.array([float(r["quality"]) for r in rr])
            stops[i,k]=[int(r["stop"]) for r in rr]
            assert np.all(stops[i,k]>=0) and stops[i,k].max()<=summary["cap"]
            np.testing.assert_allclose(legacy[:,i,k,-1],[q.mean(),np.median(q),*np.quantile(q,[.25,.75])],rtol=1e-10,atol=1e-8)
            for r in rr:
                cut,qual=float(r["cut"]),float(r["quality"])
                if qual!=0:refs_i.append(100*cut/qual)
        folder=fresh/"graphs"/g
        manifest=json.loads((folder/"manifest.json").read_text())
        identity=manifest["identity"]
        assert identity["graph"]==g and identity["patience"]==300 and identity["starts"]==30
        assert manifest["complete"] and manifest["completed_starts"]==30
        assert sha(folder/"trajectories.npz")==manifest["trajectory_sha256"]
        raw=(folder/"per_start_policy.csv").read_bytes()
        lf=raw.replace(b"\r\n",b"\n")
        assert manifest["policy_sha256"] in {hashlib.sha256(b).hexdigest() for b in (raw,lf,lf.replace(b"\n",b"\r\n"))}
        rr=select(read(folder/"per_start_policy.csv"));assert len(rr)==180
        ref=float(rr[g,METHODS[3],1]["reference"]);assert ref>0 and refs_i
        np.testing.assert_allclose(refs_i,ref,rtol=1e-10,atol=1e-8)
        refs[i]=ref
        with np.load(folder/"trajectories.npz",allow_pickle=False) as z:
            for k,m in enumerate(METHODS[3:],3):
                for s in range(1,31):
                    r=rr[g,m,s];key=f"{s:02d}_{m}_"
                    c=np.asarray(z[key+"cut"]);b=np.asarray(z[key+"best"])
                    assert c.ndim==b.ndim==1 and len(c)==len(b) and len(c)>0
                    assert np.isfinite(c).all()
                    np.testing.assert_allclose(b,np.maximum.accumulate(c),rtol=0,atol=1e-8)
                    assert int(r["stop"])==len(b)-1 and float(r["reference"])==ref
                    q=100*b/ref
                    np.testing.assert_allclose([c[0],b[-1],q[-1]],[float(r["initial"]),float(r["cut"]),float(r["quality"])],rtol=1e-10,atol=1e-8)
                    stops[i,k,s-1]=len(q)-1;fresh_runs[i,k,s]=q
        prov.append(dict(graph=g,reference=ref,historical_factor_sha256=identity["historical_factor_sha256"],fresh_factor_sha256=identity["factor_sha256"],fresh_trajectory_sha256=manifest["trajectory_sha256"],fresh_policy_sha256=manifest["policy_sha256"]))
        print("Verified",g,flush=True)
    coverage=json.loads((fresh/"coverage.json").read_text())
    assert coverage["complete"] and set(coverage["completed"])==set(graphs) and set(coverage["completed"].values())=={30}
    old_end=int(stops[:,:3].max());new_end=int(stops[:,3:].max());end=max(old_end,new_end)
    assert old_end>=1500,(old_end,"Unexpected original horizon")
    x=np.arange(end+1)
    a=np.empty((4,71,6,end+1));a[:,:,:3]=legacy[...,np.minimum(x,legacy.shape[-1]-1)]
    for i,g in enumerate(graphs):
        for k in range(3,6):
            q=np.stack([pad(fresh_runs[i,k,s],end) for s in range(1,31)])
            a[:,i,k]=np.stack([q.mean(axis=0),np.median(q,axis=0),*np.quantile(q,[.25,.75],axis=0)])
    # The three legacy curves must be unchanged at every original plotted attempt.
    np.testing.assert_array_equal(a[:,:,:3,:old_end+1],legacy[...,:old_end+1])
    for i in range(71):
        for k in range(6):
            stop=stops[i,k].max()
            np.testing.assert_allclose(a[:,i,k,stop:],np.repeat(a[:,i,k,stop:stop+1],end-stop+1,axis=1),rtol=0,atol=1e-8)
    return x,a,stops,refs,prov,old_end,new_end

def overlay(ax,x,center,lo,hi,stops,horizon,markers=True):
    """A filled method curve through the last observed attempt; dotted tail is not search."""
    for k in range(6):
        stop=int(stops[k].max());median=float(np.median(stops[k]));n=min(stop,horizon)
        c=COLORS[k];s=STYLES[k]
        ax.fill_between(x[:n+1],lo[k,:n+1],hi[k,:n+1],color=c,alpha=.10,linewidth=0)
        # Fixed marker stride preserves the original style on the full axis.
        ax.plot(x[:n+1],center[k,:n+1],color=c,ls=s,lw=1.45,
                marker=MARKERS[k] if markers else None,ms=3.1,markevery=max(1,horizon//4),label=NAMES[k])
        if stop<=horizon:
            ax.plot(x[stop:horizon+1],center[k,stop:horizon+1],color=c,ls=":",alpha=.58,lw=1.15)
            ax.scatter([stop],[center[k,stop]],facecolors="white",edgecolors=c,marker="o",s=25,zorder=5,linewidths=1)
        if median<=horizon:
            j=int(np.floor(median));ax.plot(j,center[k,j],marker="|",ms=7,mew=1.3,color=c,ls="none",zorder=5)
    reference(ax)
    ax.set(xlim=(-.025*horizon,horizon*1.025),xlabel="Attempt / completed batch",ylabel="Best-known cut attained (%)")
    lower=min(100,float(lo[:,:horizon+1].min()),float(center[:,:horizon+1].min()))
    upper=max(100,float(hi[:,:horizon+1].max()),float(center[:,:horizon+1].max()))
    margin=max(.25,.06*(upper-lower));ax.set_ylim(lower-margin,upper+margin)
def legend(fig):
    hs=[Line2D([0],[0],color=COLORS[k],ls=STYLES[k],marker=MARKERS[k],ms=4,lw=1.4,label=NAMES[k]+(" (old)" if k<3 else " (fresh)")) for k in range(6)]
    hs.extend([Line2D([0],[0],color=".35",marker="|",ls="none",label="Median stop"),Line2D([0],[0],color=".35",marker="o",markerfacecolor="white",ls=":",label="Last stop / held cut")])
    fig.legend(handles=hs,loc="lower center",bbox_to_anchor=(.5,.025),ncol=3,fontsize=8,frameon=False)
def emit(fig,path):
    # Match the old 7 x 9.1 inch page, reserving room for the shared legend.
    fig.tight_layout(pad=1.15,rect=(.03,.13,.98,.92))
    fig.savefig(path,bbox_inches=Bbox.from_bounds(0,0,*fig.get_size_inches()))
    plt.close(fig)
    with fitz.open(path) as doc:
        assert len(doc)==1;verify_page(doc[0],path.name)
def report(out,x,a,stops,stat,horizon,old_end,new_end,tag):
    folder=out/tag/stat;folder.mkdir(parents=True,exist_ok=True)
    fdir=folder/"figures";fdir.mkdir(exist_ok=True);pages=[]
    k=0 if stat=="mean" else 1
    desc="Mean and middle 50%" if k==0 else "Median and middle 50%"
    style()
    fig=plt.figure(figsize=(7,9.1));fig.suptitle("Experiment038 | extended historical overlay",fontsize=14,y=.96)
    lines=["Historical GW, random sweep and KMeansNM: original curves unchanged.",
           "Added CHS, PHS32 and PHS96: archived fresh-EVA runs, 30 starts each.",
           "Different EVA factors and starts: exploratory cross-experiment overlay.",
           "Not a controlled comparison or equal-work / equal-time benchmark.",
           "Quality = 100 x signed cut / the same archived reference per graph.",
           "One PHS attempt is a completed batch of 32 or 96 directions.",
           "Colored bands: 25th to 75th percentiles of the 30 start incumbents.",
           "Aggregate bands: IQR across graphwise means or medians.",
           "The vertical tick marks the median stopping attempt (rounded down).",
           "Open circle: last of the 30 starts stopped; dotted tail: held value.",
           "Before the last stop, some starts may already have terminated.",
           "No extrapolated improvement, new rounding, or additional EVA solves.",
           f"Original appendix horizon: {old_end:,}; added arms: {new_end:,}.",
           f"This report displays attempts 0 to {horizon:,}.",
           "In original-scale view, stops beyond the axis are not marked.",
           "See stopping_attempts.csv for exact min, median, max and all stops.",
           "All 71 G-set graphs; original graph order and colors retained."]
    for j,line in enumerate(lines):fig.text(.07,.88-j*.043,line,fontsize=10,va="top")
    path=fdir/"methods.pdf";emit(fig,path);pages.append((path,"Methods"))
    fig,ax=plt.subplots(1,1,figsize=(7,9.1));fig.suptitle("Benchmark convergence | "+desc,fontsize=14,y=.96)
    v=a[k];center=v.mean(axis=0) if k==0 else np.median(v,axis=0)
    low,high=np.quantile(v,[.25,.75],axis=0)
    overlay(ax,x,center,low,high,stops.transpose(1,0,2).reshape(6,-1),horizon)
    ax.set_title("71 equally weighted graph summaries");legend(fig)
    path=fdir/"benchmark.pdf";emit(fig,path);pages.append((path,"Benchmark convergence"))
    for i in range(0,71,6):
        title=f"{GRAPHS[i]} to {GRAPHS[min(i+5,70)]} | {desc}"
        fig,axs=plt.subplots(3,2,figsize=(7,9.1));fig.suptitle(title,fontsize=14,y=.96)
        for j,ax in enumerate(axs.flat):
            idx=i+j
            if idx>=71:ax.set_visible(False);continue
            overlay(ax,x,a[k,idx],a[2,idx],a[3,idx],stops[idx],horizon)
            ax.set_title(GRAPHS[idx])
        labels(axs);legend(fig)
        path=fdir/f"graphs_{i//6+1:02d}.pdf";emit(fig,path);pages.append((path,title))
    dest=folder/f"Experiment038_Extended_{stat.title()}_Dashboard.pdf"
    with fitz.open() as d:
        for path,title in pages:
            with fitz.open(path) as src:d.insert_pdf(src)
        d.set_toc([[1,title,j+1] for j,(_,title) in enumerate(pages)])
        d.save(dest,garbage=4,deflate=True)
    with fitz.open(dest) as d:
        assert len(d)==14
        for j,page in enumerate(d):
            verify_page(page,j);page.get_pixmap(matrix=fitz.Matrix(.6,.6))
        # G7 is the first panel on the second graph page.
        d[3].get_pixmap(matrix=fitz.Matrix(1.6,1.6)).save(folder/"G7-G12-preview.png")
    print(dest, "14 pages rendered",flush=True)

def main(old,fresh,out):
    out.mkdir(parents=True,exist_ok=True)
    x,a,stops,refs,prov,old_end,new_end=load(old,fresh)
    np.savez_compressed(out/"extended_curves.npz",x=x,graphs=GRAPHS,methods=METHODS,mean=a[0],median=a[1],q25=a[2],q75=a[3],stops=stops,references=refs)
    write(out/"source_provenance.csv",prov)
    rows=[]
    for i,g in enumerate(GRAPHS):
        for k,m in enumerate(METHODS):
            t=stops[i,k]
            rows.append(dict(graph=g,method=m,source="historical" if k<3 else "fresh-EVA",min_stop=int(t.min()),median_stop=float(np.median(t)),max_stop=int(t.max()),**{f"start_{s:02d}":int(t[s-1]) for s in range(1,31)}))
    write(out/"stopping_attempts.csv",rows)
    for stat in ("mean","median"):
        report(out,x,a,stops,stat,old_end,old_end,new_end,"original-scale")
        if new_end>old_end:report(out,x,a,stops,stat,new_end,old_end,new_end,"full-horizon")
    manifest=dict(complete=True,old_commit=LEGACY,fresh_commit=FRESH,old_horizon=old_end,fresh_added_horizon=new_end,full_horizon=int(x[-1]),graphs=71,starts=30,methods=list(METHODS),legacy_curves_sha256=sha(old/"curves.npz"),legacy_policy_sha256=sha(old/"per_start_policy.csv"),fresh_coverage_sha256=sha(fresh/"coverage.json"),legacy_curves_exact=True,plot_only=True,comparability="exploratory; mixed EVA factors and starts",bands="within-graph IQR; aggregate IQR across graph summaries")
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
    print("PASS historical overlay",manifest,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--old",type=Path,required=True);p.add_argument("--fresh",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();main(a.old,a.fresh,a.output)
