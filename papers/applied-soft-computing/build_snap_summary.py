"""Build and independently reconcile the ASC SNAP terminal table from frozen E058 receipts."""
from pathlib import Path
import csv, json, hashlib
import numpy as np
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parents[1]/"results/snap/experiment058-rank100"
RAW=SRC/"run-49432165957-1/e058-receipts-1/six-method-pilot/manifest.json"
DASH=SRC/"dashboard"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
m=read(RAW);d=read(DASH/"manifest.json")
assert d["source_manifest_sha256"]==sha(RAW) and d["pdf_sha256"]==sha(DASH/"dashboard.pdf")
assert m["expected"]==len(m["records"])==90 and not m["failures"]
assert d["starts"]==1 and d["mean_levels"]==[25,50,75,95] and d["median_levels"]==[]
methods=d["methods"]; names=["GW","KMeansNM","HS","CHS","PHS32","PHS96"]
rows=m["records"]; graphs=list(dict.fromkeys(r["graph"] for r in rows))
assert len(graphs)==15 and len(methods)==6
lookup={(r["graph"],r["method"]):r for r in rows}
good=[g for g in graphs if lookup[g,methods[0]]["reference"] is not None]
assert len(good)==14
q=np.array([[100*lookup[g,k]["best_cut"]/lookup[g,k]["reference"] for k in methods] for g in good])
cuts=np.array([[lookup[g,k]["best_cut"] for k in methods] for g in graphs])
sec=np.array([[lookup[g,k]["wall_seconds"] for k in methods] for g in graphs])
w=np.zeros((10000,len(good)));state=3801;n=len(good)
for b in range(len(w)):
    for _ in range(n):
        state=(1664525*state+1013904223)%2**32
        w[b,(state*n)//2**32]+=1/n
ci=np.quantile(w@q,[.025,.975],axis=0)
best=cuts==cuts.max(1,keepdims=True);wins=(best & (best.sum(1,keepdims=True)==1)).sum(0)
with (DASH/"method_summary.csv").open(newline="") as f:s=list(csv.DictReader(f))
assert [r["method"] for r in s]==methods
lines=[r"\begin{tabular}{@{}lrrrrrr@{}}",r"\toprule",
       r"Method & Mean & CI lower & CI upper & Median & Wins & Seconds\\",r"\midrule"]
for i,r in enumerate(s):
    vals=[q[:,i].mean(),ci[0,i],ci[1,i],np.median(q[:,i]),wins[i],sec[:,i].sum()]
    np.testing.assert_allclose(vals,[float(r[k]) for k in ("mean_quality","ci_low","ci_high","median_quality","outright_wins","total_wall_seconds")],rtol=0,atol=1e-8)
    lines.append(f"{names[i]} & {vals[0]:.3f} & {vals[1]:.3f} & {vals[2]:.3f} & {vals[3]:.3f} & {int(vals[4])} & {vals[5]:.1f}"+r"\\")
lines.extend([r"\bottomrule",r"\end{tabular}"])
(ROOT/"generated/snap-terminal.tex").write_text("\n".join(lines)+"\n")
(ROOT/"generated/snap-summary-provenance.json").write_text(json.dumps(dict(source_manifest_sha256=sha(RAW),dashboard_manifest_sha256=sha(DASH/"manifest.json"),method_summary_sha256=sha(DASH/"method_summary.csv"),source_run=49432165957,starts=1,graphs=15,reference_graphs=14,bootstrap=10000,seed=3801),indent=2)+"\n")
print("PASS SNAP terminal table: 90 verified compact paths; 14 graph bootstrap means, medians, intervals and counts reconciled.")
