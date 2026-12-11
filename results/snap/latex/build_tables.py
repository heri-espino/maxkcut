"""Generate the consolidated SNAP report's TeX tables and vector figures.
Run from results/snap/latex; no numerical optimization or VM access."""
import csv, json, hashlib, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D=Path("data"); F=Path("figures"); F.mkdir(exist_ok=True)
T=Path("tables"); T.mkdir(exist_ok=True)
cfg=json.loads((D/"experiment052-rounding.json").read_text())
suite=json.loads((D/"experiment041-snap.json").read_text())["graphs"]
snap=json.loads((D/"snapshot.json").read_text())
published=list(csv.DictReader((D/"published_per_start.csv").open(newline="")))
eva=list(csv.DictReader((D/"eva051_summary.csv").open(newline="")))
specs={g["name"]:g for g in cfg["graphs"]}
methods=cfg["methods"]
names=["GW","HS","KMeansNM","CHS","PHS32"]
colors=["#4477AA","#228833","#AA3377","#CC6677","#AA8800"]

def esc(x): return str(x).replace("_",r"\_").replace("%",r"\%").replace("&",r"\&")
def fmt(x): return "--" if x is None else f"{int(x):,}"
TABLES = {"suite":["lrrrrl","Graph & Vertices $n$ & Edges $m$ & Target $p$ & Reference $B_G$ & VM\\\\"],"eva":["lrrrrl","Graph & $p$ & Sweeps & Solver min & $F(Y)$ & Backend\\\\"],"cuts":["lrrrrrr","Graph & Reference & GW & HS & KMeansNM & CHS & PHS32\\\\"],"times":["lrrrrr","Graph & GW & HS & KMeansNM & CHS & PHS32\\\\"],"coverage":["llrrrr","Rev. & Graph & Terminal & Unfinished & Expected & Paired\\\\"]}
def write(name,rows):
    cols, heading = TABLES[name]
    body = "\n".join(" & ".join(map(str,row))+r" \\" for row in rows)
    (T/(name+".tex")).write_text(r"\begin{tabular}{"+cols+"}"+r"\toprule "+heading+r"\midrule" +"\n"+body+"\n"+r"\bottomrule\end{tabular}"+"\n")
records={}
for row in published:
    key=(row["graph"],row["method"])
    assert int(row["start"])==0 and key not in records
    assert row["factor_sha256"]==specs[key[0]]["factor_sha256"]
    records[key]=dict(cut=float(row["best_cut"]),wall=float(row["wall_seconds"]),cpu=float(row["cpu_seconds"]),initial=float(row["initial_cut"]),status="A")
assert len(records)==30
for row in snap["records"]:
    if row["version"]!="v4":continue
    key=(row["graph"],row["method"])
    assert row["start"]==0 and row["factor_sha256"]==specs[key[0]]["factor_sha256"]
    q=dict(cut=row["best_cut"],wall=row["wall_seconds"],cpu=row["cpu_seconds"],initial=row["initial_cut"],status="T" if row["status"]=="terminal_checkpoint" else "P")
    if key in records:
        for k in ("cut","wall","cpu","initial"):assert math.isclose(records[key][k],q[k],abs_tol=1e-8,rel_tol=1e-12)
    else:records[key]=q
assert len(records)==38
assert sum(x["status"]=="A" for x in records.values())==30
assert sum(x["status"]=="T" for x in records.values())==6
assert sum(x["status"]=="P" for x in records.values())==2
for g in specs:
    assert len({v["initial"] for (gg,m),v in records.items() if g==gg})<=1
write("suite",[[esc(g["name"]),fmt(g["n"]),fmt(g["m"]),fmt(math.ceil(math.sqrt(2*(g["n"]+1)))),fmt(g["reference"]),esc(specs[g["name"]]["machine"].replace("PCAG103A-","AG").replace("PCBI102-","BI")) if g["name"] in specs else "Not frozen"] for g in suite])
write("eva",[[esc(g["graph"]),g["rank"],g["sweeps"],f'{float(g["elapsed_seconds"])/60:.2f}',f'{float(g["objective"]):,.2f}',esc(g["backend"])] for g in eva])
observed=[g for g in specs if any((g,m) in records for m in methods)]
write("cuts",[[esc(g),fmt(specs[g]["reference"])]+[fmt(records[g,m]["cut"])+r"$^{"+records[g,m]["status"]+"}$" if (g,m) in records else "--" for m in methods] for g in observed])
write("times",[[esc(g)]+[f'{records[g,m]["wall"]/60:.2f}'+r"$^{"+records[g,m]["status"]+"}$" if (g,m) in records else "--" for m in methods] for g in observed])
write("coverage",[[x["version"],esc(x["graph"]),x["terminal"],x["unfinished"],x["expected_trajectories"],x["complete_paired_starts"]] for x in snap["coverage"]])
plt.rcParams.update({"font.family":"STIXGeneral","mathtext.fontset":"stix","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
for axis in ("quality","wall","cpu"):
    fig,axs=plt.subplots(4,2,figsize=(11,8),layout="constrained")
    for ax,g in zip(axs.flat,observed):
        for j,m in enumerate(methods):
            row=records.get((g,m))
            if row is None:
                ax.text(j,.06,"missing",transform=ax.get_xaxis_transform(),rotation=90,ha="center",va="bottom",fontsize=7,color="#777777");continue
            value=(100*(row["cut"]/specs[g]["reference"]-1) if axis=="quality" else row[axis]/60)
            ax.bar(j,value,color=colors[j],alpha=.55 if row["status"]=="P" else .9,hatch="//" if row["status"]=="P" else None)
        if axis=="quality":ax.axhline(0,color="#222222",lw=.6)
        ax.set_title(g.replace("_"," "),loc="left")
        ax.set_xticks(range(5),names,fontsize=8)
        ax.set_ylabel("Above reference (%)" if axis=="quality" else "Minutes")
        ax.grid(axis="y",alpha=.2)
    fig.suptitle({"quality":"v4 | observed incumbent versus frozen published cut","wall":"v4 | active elapsed rounding time","cpu":"v4 | cumulative process CPU time"}[axis])
    fig.savefig(F/(axis+".pdf"));plt.close(fig)
# Additional EVA convergence plots from the archived E051 summary; no unobserved sweep interpolation.
fig,axs=plt.subplots(1,2,figsize=(11,4.2),layout="constrained")
labels=[g["graph"].replace("_"," ") for g in eva]
axs[0].barh(labels,[100*(float(g["objective"])/float(g["baseline_objective"])-1) for g in eva],color=colors[0]);axs[0].set_xlabel("Objective gain over warm start (%)")
axs[1].barh(labels,[int(g["new_sweeps"]) for g in eva],color=colors[1]);axs[1].set_xlabel("Additional EVA sweeps")
fig.savefig(F/"eva_summary.pdf");plt.close(fig)
receipt={"published_audited":30,"additional_terminal_checkpoints":6,"unfinished":2,"observed":38,"local_all_versions":len(snap["records"]),"input_sha256":{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(D.glob("*")) if p.is_file()}}
Path("report_provenance.json").write_text(json.dumps(receipt,indent=2)+"\n")
