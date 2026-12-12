#!/usr/bin/env python3
"""Read-only audit of completed E054/E055 compact archives."""
from pathlib import Path
import csv,json,itertools
from collections import defaultdict
p=Path(__file__).resolve().parent/"data"/"small"
def read(n):
    with (p/n).open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))
a=json.loads((p/"e054_manifest.json").read_text())
b=json.loads((p/"e055_manifest.json").read_text())
assert a["complete"] and b["complete"] and not b["smoke"]
assert a["machine"].upper()==b["machine"].upper()=="PCAG103A-13"
g={r["graph"]:r for r in b["graphs"]}
assert len(g)==13 and sum(r["patterns_checked"] for r in g.values())==2165248
for r in g.values():
    assert r["exact_maximum_certified"] and r["exact_cut"]==r["hyperplane_best"]
    assert r["patterns_checked"]==2**(r["n"]-1)
    assert r["patterns_checked"]==r["verified_strict"]+r["numerical_small_or_zero"]+r["unresolved"]
    assert not r["classification_rigorous"]
methods=["gw","kmeansnm","random-sweep","centroid-sweep","parallel-sweep32","parallel-sweep96"]
rows=read("e054_per_start.csv")
keys={(r["graph"],r["method"],int(r["start"])) for r in rows}
assert len(rows)==len(keys)==2340
assert keys==set(itertools.product(g,methods,range(1,31)))
initial=defaultdict(set)
hits=defaultdict(int)
by=defaultdict(list)
for r in rows:
    k=r["graph"]; opt=int(r["exact_cut"]); c=int(r["cut"])
    assert opt==g[k]["exact_cut"] and c<=opt
    assert (r["reached_exact"]=="True")==(c==opt)
    assert r["stop"]!="cap"
    initial[k,int(r["start"])].add(int(r["initial"]))
    hits[r["method"]]+=int(c==opt)
    by[k,r["method"]].append(c)
assert all(len(v)==1 for v in initial.values())
assert sum(next(iter(v))==g[k]["exact_cut"] for (k,s),v in initial.items())==179
assert all(max(v)==g[k]["exact_cut"] for (k,m),v in by.items())
assert [hits[m] for m in methods]==[390,309,390,390,390,390]
assert len(read("e055_comparison.csv"))==104
print("PASS: 13 certified optimum values, 2,165,248 numerical pattern classifications, 2,340 paired heuristic outcomes.")
