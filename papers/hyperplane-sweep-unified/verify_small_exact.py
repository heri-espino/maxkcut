"""Verify the small-instance manuscript tables against frozen E054/E055 inputs."""
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean, median

D = Path(__file__).resolve().parent / "data" / "small-exact"
a = json.loads((D / "e054-manifest.json").read_text())
b = json.loads((D / "e055-manifest.json").read_text())
with (D / "e054-per-start.csv").open(newline="") as f:
    rows = list(csv.DictReader(f))
with (D / "e055-comparison.csv").open(newline="") as f:
    comp = list(csv.DictReader(f))
assert a["complete"] and b["complete"] and not b["smoke"]
assert a["machine"].upper() == b["machine"].upper() == "PCAG103A-13"
g = b["graphs"]
assert len(g) == len(a["graphs"]) == 13 and len(rows) == 2340 and len(comp) == 104
assert Counter(x["n"] for x in g) == {10:5, 15:4, 20:4}
assert all(x["dimension"] == math.ceil(math.sqrt(2*(x["n"]+1))) for x in g)
assert all(x["exact_maximum_certified"] and x["exact_cut"] == x["hyperplane_best"] for x in g)
assert all(x["patterns_checked"] == 2**(x["n"]-1) == x["verified_strict"] + x["numerical_small_or_zero"] + x["unresolved"] for x in g)
assert sum(x["patterns_checked"] for x in g) == 2165248
assert sum(x["verified_strict"] for x in g) == 37355
assert sum(x["unresolved"] for x in g) == 16595
assert round(sum(x["scan_wall_s"] for x in g),3) == 209.199
assert round(sum(x["original_exhaustive_wall_s"] for x in g),3) == 1.873
for n, lo, hi, binary, lp in [(10,10,256,.000147,.964),(15,104,3472,.002017,2.385),(20,755,16491,.466143,48.711)]:
    z = [x for x in g if x["n"] == n]
    assert (min(x["verified_strict"] for x in z),max(x["verified_strict"] for x in z)) == (lo,hi)
    assert round(mean(x["original_exhaustive_wall_s"] for x in z),6) == binary
    assert round(mean(x["scan_wall_s"] for x in z),3) == lp
refs = {x["graph"]: x["exact_cut"] for x in g}
shared = {}
for r in rows:
    key = (r["graph"],r["start"])
    assert int(r["exact_cut"]) == refs[r["graph"]]
    assert int(r["cut"]) <= refs[r["graph"]]
    assert (r["reached_exact"] == "True") == (int(r["cut"]) == refs[r["graph"]])
    assert shared.setdefault(key,int(r["initial"])) == int(r["initial"])
assert len(shared) == 390
assert sum(v == refs[k[0]] for k,v in shared.items()) == 179
assert len({(r["graph"],r["start"],r["method"]) for r in rows}) == 2340
expected = [
 ("gw",390,211,43.2,2.901),
 ("kmeansnm",309,130,52.0,.073),
 ("random-sweep",390,211,96.3,24.073),
 ("centroid-sweep",390,211,95.1,23.120),
 ("parallel-sweep32",390,211,354.2,117.053),
 ("parallel-sweep96",390,211,939.3,311.851),
]
for method, hits, post, med, avg in expected:
    z = [r for r in rows if r["method"] == method]
    assert len(z) == 390
    ok = [r for r in z if r["reached_exact"] == "True"]
    assert len(ok) == hits and len({r["graph"] for r in ok}) == 13
    zz = [r for r in ok if int(r["initial"]) < int(r["exact_cut"])]
    assert len(zz) == post
    assert round(median(float(r["time_to_best_s"])*1e6 for r in zz),1) == med
    assert round(mean(float(r["wall_s"])*1e3 for r in z),3) == avg
print("PASS: E054/E055 small-instance manuscript tables, 13 exact optima, 2340 paired runs and 2165248 LP checks")
