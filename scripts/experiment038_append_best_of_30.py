"""Append the two verified E038 best-of-30 bar charts to the existing dashboard."""
import argparse, csv
from pathlib import Path
import numpy as np
import pymupdf as fitz
from experiment037_report import style, save, verify_page, NAMES, COLORS
import matplotlib.pyplot as plt

def main(root, out):
    root, out = Path(root), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with (root/"data/best_of_30.csv").open(newline="", encoding="utf8") as f:
        rows=list(csv.DictReader(f))
    methods=("gw","random-sweep","kmeansnm")
    graphs=sorted({r["graph"] for r in rows},key=lambda g:int(g[1:]))
    vals={(r["graph"],r["method"]):float(r["best_quality_percent"]) for r in rows}
    assert len(graphs)==71 and len(rows)==len(vals)==213
    pages=[]
    for gap in (False, True):
        style()
        fig, axs=plt.subplots(3,1,figsize=(7,9.1))
        title="Best solutions per G-set graph | best of 30" if not gap else "Best-of-30 shortfall from reference"
        fig.suptitle(title,fontsize=14,y=.96)
        data=np.array([[vals[g,m] for m in methods] for g in graphs])
        if gap: data=100-data
        lo=min(0.,float(data.min())); hi=max(0.,float(data.max()))
        pad=max(1.,.06*(hi-lo))
        for i,ax in enumerate(axs):
            gs=graphs[i*24:(i+1)*24]
            x=np.arange(len(gs))
            for k in range(3):
                ax.bar(x+(k-1)*.25,data[i*24:i*24+len(gs),k],width=.24,color=COLORS[k],label=NAMES[k])
            ax.axhline(0 if gap else 100,color=".35",ls=":",lw=.8)
            ax.set_xticks(x,gs,rotation=90,fontsize=7)
            ax.set_xlim(-.55,len(gs)-.45)
            ax.set_ylim(lo-pad if lo<0 else 0,hi+pad)
            ax.set_ylabel("Shortfall (pp)" if gap else "Reference attained (%)")
            if i==0: ax.legend(fontsize=8,ncol=3,loc="upper center")
        fig.text(.5,.015,"Patience 300; maximum of 30 starts. "+("Lower is better." if gap else "Higher is better."),ha="center",fontsize=8)
        path=out/("best_of_30_shortfall.pdf" if gap else "best_of_30.pdf")
        save(fig,path)
        with fitz.open(path) as d: verify_page(d[0],path.name)
        pages.append((path,title))
    target=out/"Experiment038_Dashboard_Appendix.pdf"
    with fitz.open(root/"Experiment038_Dashboard_Appendix.pdf") as old, fitz.open() as combined:
        assert len(old) in (15,17)
        combined.insert_pdf(old,from_page=0,to_page=14)
        toc=[e for e in old.get_toc() if e[2]<=15]
        for path,title in pages:
            with fitz.open(path) as d: combined.insert_pdf(d)
            toc.append([1,title,len(combined)])
        combined.set_toc(toc)
        combined.save(target,garbage=4,deflate=True)
    with fitz.open(target) as d:
        assert len(d)==17
        for i,page in enumerate(d): verify_page(page,i+1)
        for i in (15,16): d[i].get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(out/f"page-{i+1}.png")
    print("Verified 17 pages; original 15 pages retained.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--output",required=True);a=p.parse_args();main(a.root,a.output)
