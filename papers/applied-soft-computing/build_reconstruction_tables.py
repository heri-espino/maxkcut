"""Build manuscript tables from frozen published summaries, with cross-checks."""
import csv
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GEN = ROOT / "generated"
METHODS = ["GW", "KMeansNM", "HS", "CHS", "PHS32", "PHS96"]

def rows(file):
    with file.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def table(name, columns, header, values):
    body = ["\\begin{tabular}{" + columns + "}", "\\toprule", " & ".join(header) + r"\\", "\\midrule"]
    body.extend(" & ".join(r) + r"\\" for r in values)
    body.extend(["\\bottomrule", "\\end{tabular}"])
    (GEN / name).write_text("\n".join(body) + "\n", encoding="utf-8")

gset = {r["method"]: r for r in rows(GEN / "six-quality.csv")}
snap = {}
for line in (GEN / "snap-terminal.tex").read_text().splitlines():
    cells = [c.strip() for c in line.rstrip("\\").split("&")]
    if cells[0] in METHODS:
        snap[cells[0]] = cells[1:4]
assert list(gset) == list(snap) == METHODS

# Independent aggregate checks against the frozen graphwise table.
archive = ROOT.parents[1] / "results" / "experiment059-wilcoxon"
graphwise = rows(archive / "graphwise.csv")
for cohort, count in [("G-set", 71), ("SNAP", 14)]:
    subset = [g for g in graphwise if g["cohort"] == cohort]
    assert len(subset) == count and len({g["graph"] for g in subset}) == count
    for method in METHODS:
        mean = statistics.mean(float(g[method]) for g in subset)
        reported = gset[method]["mean"] if cohort == "G-set" else snap[method][0]
        assert f"{mean:.3f}" == reported, (cohort, method, mean, reported)

out = []
for m in METHODS:
    mean, ci = gset[m]["mean"], gset[m]["ci95"]
    sm, sl, su = snap[m]
    out.append([m, mean, ci, sm, f"[{sl}, {su}]"])
table("reconstruction-terminal.tex", "@{}lrrrr@{}", ["Method", "G-set", "95\\% CI", "SNAP", "95\\% CI"], out)

budgets = {(r["axis"], float(r["budget"])): r for r in rows(GEN / "six-budgets.csv")}
selected = [("evaluations", 100, "100 eval."), ("evaluations", 300, "300 eval."),
            ("evaluations", 1000, "1,000 eval."), ("wall", .01, "0.01 s"),
            ("wall", .1, "0.1 s"), ("wall", 1, "1 s")]
table("reconstruction-budgets.tex", "@{}lrrrrrr@{}", ["Budget", *METHODS],
      [[label, *[budgets[(axis, b)][m] for m in METHODS]] for axis,b,label in selected])

pairs = rows(archive / "pairwise.csv")
for cohort, expected in [("G-set",14),("SNAP",9)]:
    data = [r for r in pairs if r["cohort"] == cohort]
    assert len(data) == 15
    ordered = sorted(data, key=lambda r: float(r["p_raw"]))
    previous = 0
    for i,r in enumerate(ordered):
        previous = max(previous, min(1,(15-i)*float(r["p_raw"])))
        assert abs(previous-float(r["p_holm"])) < 1e-12
    assert sum(float(r["p_holm"]) <= .05 for r in data)==expected
print("Verified 12 aggregate means, selected budget tables, 30 Holm-adjusted contrasts; no optimization run.")
