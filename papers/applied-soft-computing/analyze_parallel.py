#!/usr/bin/env python3
"""Recompute terminal summaries and check compact fresh-EVA policy archive.

No solver, factor construction, or numerical rounding is run here.
"""
from pathlib import Path
from collections import defaultdict
import csv
import json
import math
import statistics as st

root = Path(__file__).resolve().parent
data = root / "data" / "parallel"
methods = ["gw", "kmeansnm", "random-sweep", "centroid-sweep",
           "parallel-sweep32", "parallel-sweep96"]
labels = ["GW", "KMeansNM", "HS", "CHS", "PHS32", "PHS96"]
def read(name):
    with (data / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
coverage = json.loads((data / "hs96_coverage.json").read_text())
graphs = coverage["expected_graphs"]
assert len(graphs) == 71 and len(set(graphs)) == 71
assert coverage["complete"] and coverage["expected_starts"] == 30
assert coverage["completed"] == dict.fromkeys(graphs, 30)
summary = read("hs96_per_graph.csv")
# Preserve source table's graph order for exact resample reproducibility.
graphs = list(dict.fromkeys(r["graph"] for r in summary))
assert len(graphs) == 71 and set(graphs) == set(coverage["expected_graphs"])
by = {(r["graph"], r["method"]): r for r in summary}
assert len(summary) == len(by) == 426
assert set(by) == {(g,m) for g in graphs for m in methods}
policies = read("hs96_per_start_policy.csv")
patiences = {5,10,20,50,100,150,200,250,300}
seen = set()
groups = defaultdict(list)
starts = defaultdict(set)
refs = defaultdict(set)
for r in policies:
    g,m,s,p = r["graph"],r["method"],int(r["start"]),int(r["patience"])
    key = g,m,s,p
    assert key not in seen and (g,m) in by and 1 <= s <= 30 and p in patiences
    seen.add(key)
    if p == 300:
        groups[g,m].append(r)
        starts[g,s].add(float(r["initial"]))
        refs[g].add(float(r["reference"]))
        assert math.isclose(float(r["quality"]),100*float(r["cut"])/float(r["reference"]),rel_tol=1e-10)
        if m.startswith("parallel-sweep"):
            assert int(r["directions"]) == int(m.removeprefix("parallel-sweep"))*int(r["stop"])
assert len(seen) == 71*30*6*9
assert len(starts)==71*30 and all(len(x)==1 for x in starts.values())
assert len(refs)==71 and all(len(x)==1 for x in refs.values())
for key, r in by.items():
    group = groups[key]
    assert len(group) == int(r["starts"]) == 30
    def check(field, expected):
        assert math.isclose(float(r[field]), expected, rel_tol=1e-8, abs_tol=1e-8), (key,field,r[field],expected)
    cut = [float(x["cut"]) for x in group]
    check("mean",st.mean(cut)); check("median",st.median(cut)); check("best",max(cut))
    check("mean_quality",st.mean(float(x["quality"]) for x in group))
    for field,source in [("median_seconds","seconds"),("median_cpu_seconds","cpu_seconds"),("median_directions","directions")]:
        check(field,st.median(float(x[source]) for x in group))
    check("cap_count",sum(x["reason"]=="cap" for x in group))
print("Validated 115,020 unique policy rows, 12,780 terminal rows, 2,130 shared starts and 426 graph/method summaries.")
# Common 10,000 resamples. Explicit 32-bit LCG makes the report independent of
# NumPy version; use upper-order bits via multiplication and floor.
state=3801
boots=[]
for _ in range(10000):
    ix=[]
    for _ in graphs:
        state=(1664525*state+1013904223) % 2**32
        ix.append((state*len(graphs))//2**32)
    boots.append(ix)
def ci(v):
    a=sorted(sum(v[i] for i in ix)/len(ix) for ix in boots)
    def q(p):
        k=(len(a)-1)*p; j=math.floor(k)
        return a[j]+(k-j)*(a[min(j+1,len(a)-1)]-a[j])
    return q(.025),q(.975)
def quality(m):
    return [float(by[g,m]["mean_quality"]) for g in graphs]
for label,m in zip(labels,methods):
    v=quality(m)
    print(label, f"mean={st.mean(v):.3f}", "CI", tuple(round(x,3) for x in ci(v)))
for label,m in zip(labels[:-1],methods[:-1]):
    d=[x-y for x,y in zip(quality(methods[-1]),quality(m))]
    print("PHS96 -",label,f"{st.mean(d):.3f}",tuple(round(x,3) for x in ci(d)),
          sum(x>1e-9 for x in d),sum(abs(x)<=1e-9 for x in d),sum(x< -1e-9 for x in d))
