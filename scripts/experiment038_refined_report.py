"""Experiment038 postprocessing; no SDP, new cuts, or optimizer imports."""
from __future__ import annotations
import argparse,csv,json,hashlib
from pathlib import Path
import numpy as np
import pymupdf as fitz
from experiment037_report import style,save,verify_page,reference,NAMES,COLORS,STYLES
import matplotlib.pyplot as plt

METHODS=("gw","random-sweep","kmeansnm")
FOLDERS=("gw","hs","kmeansnm")
P=(5,10,20,50,100,150,200,250,300)
def read(p):
    with Path(p).open(newline="",encoding="utf-8") as f:return list(csv.DictReader(f))
def csvout(p,rows):
    with Path(p).open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
def sha(p):
    with Path(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def text_sha(p): return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def new(title,shape=(3,2)):
    style();fig,axs=plt.subplots(*shape,figsize=(7,9.1),squeeze=False)
    fig.suptitle(title,fontsize=14,y=.96);return fig,axs
def emit(out,pages,fig,slug,title):
    p=out/"figures"/(slug+".pdf");p.parent.mkdir(parents=True,exist_ok=True);save(fig,p)
    with fitz.open(p) as d:assert len(d)==1;verify_page(d[0],slug)
    pages.append((p,title))
def combine(out,pages,name):
    target=out/name
    with fitz.open() as d:
        for p,title in pages:
            with fitz.open(p) as src:d.insert_pdf(src)
        d.set_toc([[1,title,i+1] for i,(_,title) in enumerate(pages)])
        d.save(target,garbage=4,deflate=True)
    with fitz.open(target) as d:
        assert len(d)==len(pages)
        for i,page in enumerate(d):
            verify_page(page,f"{name}:{i+1}")
            page.get_pixmap(matrix=fitz.Matrix(.5,.5)) # render every page, not just inspect text
    print(target,len(pages),"pages verified",flush=True)
def legend(ax):ax.legend(fontsize=8,loc="best")
def line(ax,x,y,k,**kw):
    ax.plot(x,y,color=COLORS[k],ls=STYLES[k],label=NAMES[k],**kw)
def intro(out,pages,title,lines):
    style();fig=plt.figure(figsize=(7,9.1));fig.suptitle(title,fontsize=15,y=.96)
    for j,s in enumerate(lines):fig.text(.075,.88-j*.044,s,fontsize=10,va="top")
    emit(out,pages,fig,"methods",title)
def load_data(data):
    summary=json.loads((data/"summary.json").read_text())
    assert summary["complete"] and summary["graphs"]==71 and summary["starts"]==30 and summary["new_eva_solves"]==0
    pg=read(data/"per_graph_policy.csv");graphs=list(dict.fromkeys(r["graph"] for r in pg))
    assert len(graphs)==71 and graphs==sorted(graphs,key=lambda g:int(g[1:]))
    rows=read(data/"per_start_policy.csv")
    keys={(r["graph"],r["method"],int(r["start"]),int(r["patience"])):r for r in rows}
    assert len(rows)==len(keys)==71*3*30*len(P)
    fields=("quality","seconds","stop","intervals","demo_quality")
    a={key:np.array([[[[float(keys[g,m,s,p][key]) for p in P] for s in range(1,31)] for m in METHODS] for g in graphs]) for key in fields}
    assert all(np.isfinite(v).all() for v in a.values()) and np.all(a["seconds"]>=0)
    with np.load(data/"curves.npz",allow_pickle=False) as f:z={k:f[k] for k in f.files}
    end=int(a["stop"][...,-1].max());assert z["mean"].shape==(71,3,summary["cap"]+1)
    np.testing.assert_allclose(z["mean"][:,:,end],a["quality"][...,-1].mean(axis=2),atol=1e-9)
    np.testing.assert_allclose(z["median"][:,:,end],np.median(a["quality"][...,-1],axis=2),atol=1e-9)
    return graphs,a,z,end

def compact(data,out):
    graphs,a,z,end=load_data(data); out.mkdir(parents=True,exist_ok=True)
    q=a["quality"];secs=a["seconds"]
    med=np.median(q,axis=2); avg=q.mean(axis=2)
    boot=np.random.default_rng(3801).integers(0,71,(10000,71))
    weights=np.stack([np.bincount(i,minlength=71) for i in boot])/71
    def ci(x):return np.quantile(weights@x,[.025,.975],axis=0)
    rows=[]; paired=[]; graph_rows=[]
    for k,m in enumerate(METHODS):
        for j,p in enumerate(P):
            lo,hi=ci(avg[:,k,j])
            rows.append(dict(method=m,patience=p,median_of_graph_medians=float(np.median(med[:,k,j])),mean_of_graph_means=float(avg[:,k,j].mean()),mean_ci_low=float(lo),mean_ci_high=float(hi),median_of_graph_median_seconds=float(np.median(np.median(secs[:,k,:,j],axis=1))),mean_seconds=float(secs[:,k,:,j].mean()),sum_search_seconds=float(secs[:,k,:,j].sum())))
            for i,g in enumerate(graphs):
                x=q[i,k,:,j]; t=secs[i,k,:,j]
                graph_rows.append(dict(graph=g,method=m,patience=p,median_quality=float(np.median(x)),mean_quality=float(x.mean()),q25=float(np.quantile(x,.25)),q75=float(np.quantile(x,.75)),best_quality=float(x.max()),median_seconds=float(np.median(t)),mean_seconds=float(t.mean()),total_seconds=float(t.sum()),median_attempts=float(np.median(a["stop"][i,k,:,j]))))
    for j,p in enumerate(P):
        for k,l in ((1,0),(2,0),(1,2)):
            x=avg[:,k,j]-avg[:,l,j];d=med[:,k,j]-med[:,l,j];lo,hi=ci(x)
            paired.append(dict(patience=p,method=METHODS[k],baseline=METHODS[l],mean_paired_difference_pp=float(x.mean()),mean_ci_low=float(lo),mean_ci_high=float(hi),median_paired_graph_median_difference_pp=float(np.median(d)),median_graph_wins=int((d>1e-9).sum()),ties=int((abs(d)<=1e-9).sum()),losses=int((d< -1e-9).sum())))
    csvout(out/"median_mean_summary.csv",rows);csvout(out/"paired_median_mean.csv",paired);csvout(out/"per_graph_statistics.csv",graph_rows)
    mdir=out/"median";mdir.mkdir(exist_ok=True);pages=[]
    intro(mdir,pages,"Experiment038 | median report",[
        "71 G-set graphs; 30 paired starts; fixed EVA factors.",
        "GW: independent Gaussian hyperplanes; keep best signed cut.",
        "HS: Gaussian tangent, exact semicircle sweep; retain strict record.",
        "KMeansNM: antipodal spherical Lloyd; retain best signed cut.",
        "Patience = consecutive attempts without a strict record; cap 5,000.",
        "KMeansNM may stop at stable assignments; no new optimization.",
        "Quality = 100 x signed incumbent cut / archived best-known cut.",
        "Primary statistic: median of 30 starts, then median across graphs.",
        "Middle 50% bands show start variability, not confidence intervals.",
        "Mean CI: 10,000 graph-bootstrap resamples; nominal 95%.",
        "Each graph has equal weight; same graph draws for paired contrasts.",
        "Fixed benchmark: no inference to all possible graphs is implied.",
        "Stopped incumbent curves are held constant for summaries only.",
        "No extra attempts are inferred after the observed stopping time.",
        "Smaller patience policies are first hits on the same trajectories.",
        "Timing and original mean report are kept separately."])
    fig,axs=new("Patience sensitivity | median and mean uncertainty")
    for k in range(3):
        v=np.median(med[:,k],axis=0); x=avg[:,k]
        line(axs[0,0],P,v,k,marker=".");line(axs[0,1],P,x.mean(axis=0),k,marker=".")
        lo,hi=ci(x);axs[0,1].fill_between(P,lo,hi,color=COLORS[k],alpha=.13)
        line(axs[1,0],P,np.r_[0,np.median(np.diff(med[:,k],axis=1),axis=0)],k,marker=".")
        for ax,key in ((axs[1,1],"stop"),(axs[2,0],"seconds"),(axs[2,1],"intervals")):
            line(ax,P,np.median(np.median(a[key][:,k],axis=1),axis=0),k,marker=".")
    for ax,label in zip(axs.flat,("Median quality (%)","Mean quality (%) | 95% CI","Median paired marginal gain (pp)","Median attempts","Median search seconds","Median evaluated intervals")):
        ax.set(xlabel="Patience",ylabel=label)
    legend(axs[0,0]);emit(mdir,pages,fig,"patience","Patience sensitivity")
    t=np.arange(end+1);grid=np.unique(np.r_[np.linspace(0,end,241,dtype=int),end])
    fig,axs=new("Convergence | median and separate mean confidence band")
    for k in range(3):
        line(axs[0,0],t,np.median(z["median"][:,k,:end+1],axis=0),k)
        x=z["mean"][:,k,:end+1];line(axs[0,1],t,x.mean(axis=0),k);lo,hi=ci(x[:,grid]);axs[0,1].fill_between(grid,lo,hi,color=COLORS[k],alpha=.13)
        h=z["hazard"][:,k].sum(axis=0);good=h[:,0]>0
        line(axs[1,0],np.flatnonzero(good),h[good,1]/h[good,0],k)
        line(axs[1,1],np.flatnonzero(good),h[good,0],k)
        for ax,ids in ((axs[2,0],range(36)),(axs[2,1],range(36,71))):
            ids=list(ids);line(ax,range(len(ids)),med[ids,k,-1],k,marker=".",ms=3,lw=.85);ax.set_xticks(range(len(ids)),[graphs[i] for i in ids],rotation=90,fontsize=6);reference(ax)
    for ax in axs[0]:reference(ax);ax.set_xlabel("Attempt")
    axs[0,0].set_ylabel("Median quality (%)");axs[0,1].set_ylabel("Mean quality (%)")
    axs[1,0].set(xlabel="Prior failures",ylabel="Conditional record probability");axs[1,1].set(xlabel="Prior failures",ylabel="At-risk attempts",yscale="log")
    for ax in axs[2]:ax.set_ylabel("Final median quality (%)")
    legend(axs[0,0]);emit(mdir,pages,fig,"convergence","Adaptive convergence")
    for i in range(0,71,6):
        title=f"{graphs[i]} to {graphs[min(i+5,70)]} | median and IQR";fig,axs=new(title)
        for j,ax in enumerate(axs.flat):
            n=i+j
            if n>=71:ax.set_visible(False);continue
            for k in range(3):
                line(ax,t,z["median"][n,k,:end+1],k,lw=1.2)
                ax.fill_between(t,z["low"][n,k,:end+1],z["high"][n,k,:end+1],color=COLORS[k],alpha=.13,linewidth=0)
            ax.set(title=graphs[n],xlabel="Attempt",ylabel="Quality (%)");reference(ax)
            if j==0:legend(ax)
        emit(mdir,pages,fig,f"graphs_{i//6+1:02d}",title)
    fig,axs=new("Final median quality by graph | patience 300",(3,1))
    for i,ax in enumerate(axs.flat):
        ids=np.arange(i*24,min((i+1)*24,71));x=np.arange(len(ids))
        for k in range(3):ax.bar(x+(k-1)*.26,med[ids,k,-1],width=.25,color=COLORS[k],label=NAMES[k])
        reference(ax);ax.set_xticks(x,[graphs[j] for j in ids],rotation=90,fontsize=7);ax.set_ylabel("Median quality (%)");ax.set_ylim(0,max(105,float(med.max())+2))
        if i==0:legend(ax)
    emit(mdir,pages,fig,"final_median","Graphwise median bars");combine(mdir,pages,"Experiment038_Median_Dashboard.pdf")

    rdir=out/"runtime";rdir.mkdir(exist_ok=True);pages=[]
    intro(rdir,pages,"Experiment038 | recorded computing time",[
        "Recorded search seconds include inherited E037 prefix timings.",
        "They sum measured candidate operations, not end-to-end wall time.",
        "No EVA/SDP solve is included; audits, I/O and orchestration excluded.",
        "Parallel worker contention and timing noise may affect durations.",
        "Summed seconds are not elapsed workflow time or pure CPU time.",
        "GW attempt: one Gaussian hyperplane and signed-cut evaluation.",
        "HS attempt: exact semicircle sweep and signed-cut evaluation.",
        "KMeansNM attempt: spherical assignment and centroid update.",
        "One HS attempt may examine many intervals; attempts are not equal cost.",
        "Times at lower patience are first-hit prefixes, not repeated runs.",
        "Median of graph medians and mean of graph means are both reported.",
        "Quality versus time uses final policy summaries, not equal-time trials.",
        "All 6,390 final start records are included; no timing imputation."])
    final=secs[...,-1];fig,axs=new("Search-time distribution | patience 300")
    for k in range(3):
        v=final[:,k].ravel();assert (v>0).all()
        sv=np.sort(v);line(axs[0,0],sv,np.arange(1,len(v)+1)/len(v),k)
        for ax,val in ((axs[0,1],np.median(np.median(final[:,k],axis=1))),(axs[1,0],v.mean()),(axs[1,1],v.sum()),(axs[2,0],a["stop"][:,k,:,-1].mean()),(axs[2,1],a["intervals"][:,k,:,-1].mean())):
            ax.bar(k,val,color=COLORS[k])
    axs[0,0].set(xscale="log",xlabel="Seconds per start",ylabel="Empirical CDF");legend(axs[0,0])
    for ax,label in zip(list(axs.flat)[1:],("Median search seconds","Mean search seconds","Summed search seconds","Mean attempts","Mean evaluated intervals")):
        ax.set_xticks(range(3),["GW","HS","KM"]);ax.set_ylabel(label);ax.set_yscale("log")
    emit(rdir,pages,fig,"distribution","Timing distribution and effort")
    fig,axs=new("Graphwise median and mean search time",(3,1))
    for i,ax in enumerate(axs.flat):
        ids=np.arange(i*24,min((i+1)*24,71));x=np.arange(len(ids))
        for k in range(3):
            line(ax,x,np.median(final[ids,k],axis=1),k,marker=".",ms=3)
            ax.scatter(x,final[ids,k].mean(axis=1),color=COLORS[k],marker="x",s=8)
        ax.set_xticks(x,[graphs[j] for j in ids],rotation=90,fontsize=7);ax.set(yscale="log",ylabel="Search seconds")
        if i==0:legend(ax);ax.set_title("Lines: median of 30; crosses: mean of 30",fontsize=10)
    emit(rdir,pages,fig,"graph_times","Graphwise timings")
    fig,axs=new("Quality and cost versus patience")
    for k in range(3):
        mt=secs[:,k].mean(axis=(0,1));mdt=np.median(np.median(secs[:,k],axis=1),axis=0)
        line(axs[0,0],P,mt,k,marker=".");line(axs[0,1],P,mdt,k,marker=".")
        line(axs[1,0],mt,avg[:,k].mean(axis=0),k,marker=".")
        line(axs[1,1],mdt,np.median(med[:,k],axis=0),k,marker=".")
        line(axs[2,0],P,a["stop"][:,k].mean(axis=(0,1)),k,marker=".")
        line(axs[2,1],P,a["intervals"][:,k].mean(axis=(0,1)),k,marker=".")
    for ax,x,y in zip(axs.flat,("Patience","Patience","Mean search seconds","Median search seconds","Patience","Patience"),("Mean seconds","Median seconds","Mean quality (%)","Median quality (%)","Mean attempts","Mean intervals")):ax.set(xlabel=x,ylabel=y)
    axs[1,0].set_xscale("log");axs[1,1].set_xscale("log");axs[2,1].set_yscale("log");legend(axs[0,0])
    emit(rdir,pages,fig,"tradeoff","Patience quality-cost tradeoff");combine(rdir,pages,"Experiment038_Runtime_Dashboard.pdf")

def detailed(data,out):
    graphs,a,z,end=load_data(data)
    manifest=json.loads((out/"trajectory_manifest.json").read_text())
    assert manifest["source_manifest_sha256"]==text_sha(data/"storage_manifest.json") and manifest["policy_sha256"]==text_sha(data/"per_start_policy.csv")
    records={x["path"]:x for x in manifest["files"]};assert len(records)==213
    for k,folder in enumerate(FOLDERS):
        dest=out/folder;pages=[]
        intro(dest,pages,f"Experiment038 | {NAMES[k]} trajectories",[
            "Each graph has 30 paired starts; same frozen EVA factor.",
            "Faint lines (alpha 0.30) show observed incumbent trajectories.",
            "The lines end at the actual stopping attempt.",
            "Bold solid line: median; dashed line: arithmetic mean.",
            "For summaries only, stopped incumbents carry forward.",
            "The reference line is the archived best-known cut (100%).",
            "Patience 300; KMeansNM may stop at stable assignments.",
            "A cap of 5,000 applies; all graph starts remain in data files.",
            "NPZ files contain raw candidate cuts and measured seconds.",
            "Offsets delimit the 30 starts; no fabricated attempts.",
            "The time axis is attempt count, not equal compute budget.",
            "SHA-verified original E037 and E038 archives; no optimization."])
        for i in range(0,71,4):
            title=f"{NAMES[k]} | {graphs[i]} to {graphs[min(i+3,70)]}";fig,axs=new(title,(2,2))
            for j,ax in enumerate(axs.flat):
                idx=i+j
                if idx>=71:ax.set_visible(False);continue
                g=graphs[idx];p=dest/"trajectories"/f"{g}.npz";item=records[p.relative_to(out).as_posix()];assert sha(p)==item["sha256"]
                with np.load(p,allow_pickle=False) as f:
                    off=f["offsets"];c=f["cut"];ref=float(f["reference"])
                    assert len(off)==31 and off[0]==0 and off[-1]==len(c) and (np.diff(off)>0).all()
                    endg=int(np.diff(off).max());q=[]
                    for s in range(30):
                        v=100*np.maximum.accumulate(c[off[s]:off[s+1]])/ref
                        assert len(v)==int(a["stop"][idx,k,s,-1])+1
                        np.testing.assert_allclose(v[-1],a["quality"][idx,k,s,-1],atol=1e-9)
                        ax.plot(np.arange(len(v)),v,color=COLORS[k],alpha=.3,lw=.65,rasterized=True,label="30 starts" if s==0 else None)
                        q.append(np.pad(v,(0,endg-len(v)),mode="edge"))
                    q=np.asarray(q)
                    np.testing.assert_allclose(q.mean(axis=0),z["mean"][idx,k,:endg],atol=1e-9)
                    np.testing.assert_allclose(np.median(q,axis=0),z["median"][idx,k,:endg],atol=1e-9)
                    ax.plot(np.median(q,axis=0),color="#111111",lw=1.6,label="Median")
                    ax.plot(q.mean(axis=0),color="#555555",ls="--",lw=1.5,label="Mean")
                reference(ax);ax.set(title=g,xlabel="Attempt",ylabel="Best-known cut attained (%)")
                if j==0:legend(ax)
            emit(dest,pages,fig,f"graphs_{i//4+1:02d}",title)
        combine(dest,pages,f"Experiment038_{folder}_Trajectories.pdf")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",required=True,type=Path);p.add_argument("--output",required=True,type=Path);p.add_argument("--mode",choices=("compact","detailed"),required=True);a=p.parse_args()
    (compact if a.mode=="compact" else detailed)(a.data,a.output)
