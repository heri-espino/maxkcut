"""Read-only E052 local checkpoint snapshot; no graph or EVA factor loads."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import platform
import tempfile
from pathlib import Path
import numpy as np

VERSIONS = {
    "v1": ("five-methods-v1", "experiment052-five-rounding-methods-v1", 48),
    "v2": ("five-methods-patience10-v2", "experiment052-five-rounding-methods-patience10-v2", 48),
    "v3": ("five-methods-patience10-batch10-v3", "experiment052-five-rounding-methods-patience10-batch10-v3", 48),
    "v4": ("five-methods-one-seed-patience10-batch10-v4", "experiment052-five-rounding-methods-one-seed-patience10-batch10-v4", 1),
}
METHODS = ("gw", "random-sweep", "kmeansnm", "centroid-sweep", "parallel-sweep32")
NAMES = ("GW", "HS", "KMeansNM", "CHS", "Parallel HS32")
KEYS = ("cut", "best", "wall_ns", "cpu_ns", "directions", "intervals")
AXES = ("round", "directions", "wall_ns", "cpu_ns")
XLABEL = ("Completed rounds", "Completed proposals / directions", "Active wall seconds", "Process CPU seconds")
STOP = {"patience", "stable", "joint_horizon", "round_limit", "certified_optimum"}

def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def dump(p, obj):
    p.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")

def csvout(p, rows, fields):
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()

def inspect_trace(p, spec, protocol, method, start, machine):
    # NPZ members are lazy: read only small scalar arrays and JSON state.
    # Never decompress record_labels, normals, graph, or factor matrices.
    before = p.stat()
    with np.load(p, allow_pickle=False) as z:
        state = json.loads(str(z["state"].item()))
        key = state["key"]
        if any(key.get(k) != v for k, v in dict(protocol=protocol, graph=spec["name"], start=start, method=method, factor_sha256=spec["factor_sha256"]).items()):
            raise ValueError("checkpoint identity mismatch")
        if str(key.get("machine", "")).upper() != machine.upper():
            raise ValueError("checkpoint machine mismatch")
        a = {k: z[k] for k in KEYS}
        reason = str(z["reason"].item())
    after = p.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("checkpoint changed during read")
    n = len(a["cut"])
    if n < 1 or any(v.ndim != 1 or len(v) != n or not np.isfinite(v).all() for v in a.values()):
        raise ValueError("invalid scalar array dimensions or values")
    if not (np.array_equal(a["best"], np.maximum.accumulate(a["cut"])) and np.all(a["cut"] >= 0) and np.all(a["cut"] <= spec["m"])):
        raise ValueError("invalid incumbent / graph edge bound")
    if any(a[k][0] != 0 or np.any(np.diff(a[k]) < 0) for k in ("wall_ns", "cpu_ns", "directions", "intervals")):
        raise ValueError("invalid cumulative effort or clock")
    if not np.all(np.diff(a["directions"]) == (32 if method == "parallel-sweep32" else 1)):
        raise ValueError("unexpected direction counts")
    if reason != (state["reason"] or "incomplete") or reason not in STOP | {"incomplete"}:
        raise ValueError("invalid stop reason")
    if reason == "certified_optimum" and a["best"][-1] != spec["m"]:
        raise ValueError("invalid edge-bound optimum")
    return a, reason, key

def inventory(root):
    # Bounded traversal of experiment-specific archive roots only, no disk crawl.
    rows = []
    for e in sorted(root.glob("experiment0*")):
        if not e.is_dir() or not e.name[10:].isdigit() or not 41 <= int(e.name[10:]) <= 52:
            continue
        for protocol in sorted(e.iterdir()):
            if not protocol.is_dir(): continue
            for graph in sorted(protocol.iterdir()):
                if not graph.is_dir(): continue
                files = [n for n in ("factor.json", "graph.json", "eva-q16-state.json", "state.json", "baseline.json", "sweeps.jsonl") if (graph / n).is_file()]
                starts = sum(1 for p in graph.iterdir() if p.is_dir() and p.name.isdigit()) if e.name == "experiment052" else 0
                if not files and not starts: continue
                rank = None; factor = None
                try:
                    if "factor.json" in files:
                        d = read(graph / "factor.json"); rank = d.get("rank"); factor = d.get("factor_sha256")
                except (ValueError, OSError): pass
                rows.append(dict(experiment=e.name, archive=protocol.name, graph=graph.name, metadata=";".join(files), start_directories=starts, rank=rank, factor_sha256=factor))
    return rows

def export(root, out, config, machine):
    if not root.is_dir(): raise FileNotFoundError(root)
    out.mkdir(parents=True, exist_ok=False)
    specs = {g["name"]:g for g in read(config)["graphs"]}
    rows, rejected, coverage = [], [], []
    inv = inventory(root)
    csvout(out/"archive_inventory.csv", inv, ["experiment","archive","graph","metadata","start_directories","rank","factor_sha256"])
    for version, (folder, protocol, starts) in VERSIONS.items():
        directory = root/"experiment052"/folder
        for graph, spec in specs.items():
            gdir = directory/graph
            if not gdir.is_dir() and spec["machine"].upper() != machine.upper(): continue
            subset = []
            for start in range(starts):
                group = []
                for method in METHODS:
                    p = gdir/f"{start:02d}"/(method+".npz")
                    if not p.is_file(): continue
                    try:
                        a, reason, key = inspect_trace(p, spec, protocol, method, start, machine)
                        group.append((p, method, a, reason, key))
                    except (OSError, ValueError, KeyError, EOFError, TypeError) as exc:
                        rejected.append(dict(path=p.relative_to(root).as_posix(), error=str(exc)))
                if len({float(a["cut"][0]) for _,_,a,_,_ in group}) > 1:
                    rejected.extend(dict(path=p.relative_to(root).as_posix(),error="paired initial cuts differ") for p,*_ in group)
                    continue
                for p, method, a, reason, key in group:
                    dest = out/"traces"/version/graph/f"{start:02d}"/(method+".npz")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    np.savez_compressed(dest, **a)
                    row = dict(version=version, protocol=protocol, graph=graph, method=method, start=start, rank=spec["rank"], factor_sha256=spec["factor_sha256"], reference=spec.get("reference"), edges=spec["m"], initial_cut=float(a["cut"][0]), best_cut=float(a["best"][-1]), rounds=len(a["cut"])-1, directions=int(a["directions"][-1]), wall_seconds=float(a["wall_ns"][-1])/1e9, cpu_seconds=float(a["cpu_ns"][-1])/1e9, reason=reason, status="unfinished_checkpoint" if reason=="incomplete" else "terminal_checkpoint", path=dest.relative_to(out).as_posix(), compact_sha256=digest(dest), source_path=p.relative_to(root).as_posix(), source_size=p.stat().st_size, source_mtime_ns=p.stat().st_mtime_ns, source_identity=key)
                    subset.append(row); rows.append(row)
            paired = sum(all(any(x["start"]==s and x["method"]==m and x["status"]=="terminal_checkpoint" for x in subset) for m in METHODS) for s in range(starts))
            coverage.append(dict(version=version,graph=graph,expected_starts=starts,expected_trajectories=starts*len(METHODS),observed=len(subset),terminal=sum(x["status"]=="terminal_checkpoint" for x in subset),unfinished=sum(x["status"]=="unfinished_checkpoint" for x in subset),complete_paired_starts=paired))
    dump(out/"snapshot.json",dict(machine=machine,archive_root=str(root),validation="checkpoint identity and scalar consistency only; no independent partition re-score",coverage=coverage,records=rows,rejected=rejected))
    fields=list(rows[0]) if rows else ["version","graph","method","start","status"]
    csvout(out/"per_start.csv",rows,fields)
    csvout(out/"coverage.csv",coverage,list(coverage[0]) if coverage else ["version","graph"])
    print(json.dumps(dict(machine=machine,inventory_entries=len(inv),observed=len(rows),rejected=len(rejected),coverage=coverage),indent=2),flush=True)

def plot(root):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    doc=read(root/"snapshot.json")
    rows=doc["records"]
    for row in rows:
        if digest(root/row["path"])!=row["compact_sha256"]: raise ValueError("snapshot checksum mismatch")
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
    colors=plt.get_cmap("tab10").colors
    pages=0
    with PdfPages(root/"Experiment052_PCAG15_Partial_Dashboards.pdf") as pdf:
        fig, ax=plt.subplots(figsize=(12,8),layout="constrained"); ax.axis("off")
        ax.set_title("Experiment052 | PCAG103A-15 checkpoint snapshot",loc="left",fontsize=18,pad=20)
        table=[[x["version"],x["graph"],x["terminal"],x["unfinished"],x["expected_trajectories"],x["complete_paired_starts"]] for x in doc["coverage"]]
        if table:
            t=ax.table(cellText=table,colLabels=["Revision","Graph","Terminal","Unfinished","Expected","Paired complete"],loc="center",cellLoc="center");t.auto_set_font_size(False);t.set_fontsize(9);t.scale(1,1.6)
        ax.text(.02,.05,"Read-only scalar validation; not an independent partition audit.\nSeparate protocol revisions. Unfinished lines stop at their last durable checkpoint.\nMissing paths are not zero results. No imputed values or significance claims.",transform=ax.transAxes,va="bottom")
        pdf.savefig(fig);plt.close(fig);pages+=1
        for c in doc["coverage"]:
            subset=[x for x in rows if x["version"]==c["version"] and x["graph"]==c["graph"]]
            if not subset: continue
            fig,axs=plt.subplots(2,2,figsize=(14,8),layout="constrained")
            for j,(ax,axis) in enumerate(zip(axs.flat,AXES)):
                seen=set()
                for row in subset:
                    k=METHODS.index(row["method"]); denominator=row["reference"] or row["edges"]
                    with np.load(root/row["path"],allow_pickle=False) as z:
                        y=100*z["best"]/denominator
                        x=np.arange(len(y)) if axis=="round" else z[axis]/(1e9 if axis.endswith("_ns") else 1)
                    label=NAMES[k] if k not in seen else None;seen.add(k)
                    incomplete=row["status"]=="unfinished_checkpoint"
                    ax.step(x,y,where="post",color=colors[k],ls="--" if incomplete else "-",alpha=.8 if c["expected_starts"]==1 else .25,lw=1.2,label=label)
                    ax.scatter([x[-1]],[y[-1]],color=colors[k],marker="x" if incomplete else ".",s=14,alpha=.7)
                ax.set(xlabel=XLABEL[j],ylabel="% published reference" if subset[0]["reference"] else "% edge bound")
                ax.grid(alpha=.2); ax.legend(fontsize=8,loc="best")
            fig.suptitle(f'{c["version"]} | {c["graph"]} | rank {subset[0]["rank"]} | {c["terminal"]} terminal, {c["unfinished"]} unfinished / {c["expected_trajectories"]} expected\nSolid: terminal; dashed: unfinished. Individual observed starts only; no pooled revisions.')
            pdf.savefig(fig);plt.close(fig);pages+=1
    dump(root/"report_receipt.json",dict(pages=pages,observed_trajectories=len(rows),machine=doc["machine"]))
    print("Generated",pages,"pages",flush=True)

def test():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);p=root/"archive";p.mkdir()
        spec=dict(name="toy",machine="TEST",rank=2,m=4,reference=3,factor_sha256="fixture")
        cfg=root/"config.json";dump(cfg,{"graphs":[spec]})
        v=VERSIONS["v4"];d=p/"experiment052"/v[0]/"toy"/"00";d.mkdir(parents=True)
        for method in ("gw","parallel-sweep32"):
            key=dict(protocol=v[1],graph="toy",start=0,method=method,factor_sha256="fixture",machine="TEST")
            reason=None if method=="gw" else "patience"
            np.savez(d/(method+".npz"),cut=[1.,2.],best=[1.,2.],wall_ns=[0,9],cpu_ns=[0,4],directions=[0,32 if method=="parallel-sweep32" else 1],intervals=[0,2],state=np.asarray(json.dumps(dict(key=key,reason=reason))),reason=np.asarray(reason or "incomplete"))
        out=root/"out";export(p,out,cfg,"TEST")
        doc=read(out/"snapshot.json")
        assert len(doc["records"])==2 and not doc["rejected"]
        assert {x["status"] for x in doc["records"]}=={"terminal_checkpoint","unfinished_checkpoint"}
        plot(out)
        assert read(out/"report_receipt.json")["pages"]==2
        print("PASS synthetic snapshot and partial report")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["export","plot","test"])
    p.add_argument("--archive-root",type=Path);p.add_argument("--output",type=Path);p.add_argument("--config",type=Path);p.add_argument("--machine",default=platform.node())
    a=p.parse_args()
    if a.action=="test":test()
    elif a.action=="export":export(a.archive_root,a.output,a.config,a.machine)
    else:plot(a.output)
