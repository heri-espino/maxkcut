"""Replot published six-method convergence summaries; no optimization."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "results/gset/experiment038-patience300/full/refined/six-methods"
METHODS = ("gw", "kmeansnm", "random-sweep", "centroid-sweep", "parallel-sweep32", "parallel-sweep96")
LABELS = ("GW", "KMeansNM", "HS", "CHS", "PHS-32", "PHS-96")
COLORS = ("#4477AA", "#AA3377", "#228833", "#CC6677", "#AA8800", "#66CCEE")
STYLES = ("--", ":", "-", "-.", "--", "-")
plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix",
                     "font.size": 10, "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .18})

def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def main():
    manifest = json.loads((SOURCE / "manifest.json").read_text())
    assert manifest["complete"] and manifest["trajectories"] == 12780
    assert manifest["graphs"] == 71 and manifest["starts"] == 30
    assert tuple(manifest["methods"]) == METHODS
    summary_path = SOURCE / "comparisons/benchmark_summary.csv"
    summary = {(r["metric"], r["method"]): float(r["center"]) for r in read(summary_path)}
    terminal = [93.877, 93.824, 95.386, 95.514, 95.825, 95.952]
    np.testing.assert_allclose([summary["Mean quality", m] for m in METHODS], terminal, atol=.0005, rtol=0)
    hashes = {}
    for kind, prefix in (("iterations", "attempt"), ("seconds", "seconds")):
        for stat in ("mean", "median"):
            path = SOURCE / f"{kind}-{stat}" / "benchmark.csv"
            rows = read(path)
            groups = [[r for r in rows if r["method"] == m] for m in METHODS]
            x = np.array([float(r["x"]) for r in groups[0]])
            expected_n = 1851 if kind == "iterations" else 500
            assert len(x) == expected_n and x[0] == 0 and np.all(np.diff(x) > 0)
            np.testing.assert_allclose(x[-1], manifest["attempt_horizon" if kind == "iterations" else "elapsed_horizon_s"], rtol=0, atol=1e-8)
            fig, ax = plt.subplots(figsize=(6.4, 3.7), layout="constrained")
            for j, (m, group) in enumerate(zip(METHODS, groups)):
                np.testing.assert_array_equal(x, [float(r["x"]) for r in group])
                y, lo, hi = (np.array([float(r[k]) for r in group]) for k in ("center", "low", "high"))
                assert np.isfinite([y, lo, hi]).all() and np.all(lo <= hi)
                assert np.all(np.diff(y) >= -1e-8)
                np.testing.assert_allclose(y[-1], summary[("Mean quality" if stat == "mean" else "Median quality"), m], rtol=0, atol=1e-8)
                if j == 0:
                    initial = y[0]
                else:
                    np.testing.assert_allclose(y[0], initial, rtol=0, atol=1e-8)
                ax.fill_between(x, lo, hi, step="post", color=COLORS[j], alpha=.10, linewidth=0)
                ax.step(x, y, where="post", color=COLORS[j], ls=STYLES[j], lw=1.5, label=LABELS[j])
            ax.set(xlim=(x[0], x[-1]), ylabel=f"{stat.capitalize()} reference quality (%)",
                   xlabel="Completed attempts (batches for PHS)" if kind == "iterations" else "Elapsed search time (s; symlog)")
            if kind == "seconds":
                ax.set_xscale("symlog", linthresh=x[1])
            ax.legend(ncol=2, loc="lower right", fontsize=8, framealpha=.95)
            out = HERE / "figures" / f"six-{prefix}-{stat}.pdf"
            out.parent.mkdir(exist_ok=True)
            fig.savefig(out)
            plt.close(fig)
            hashes[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (summary_path, SOURCE / "manifest.json", SOURCE / "comparisons/paired_comparisons.csv", SOURCE / "comparisons/patience_summary.csv"):
        hashes[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    (HERE / "data" / "six-method-provenance.json").write_text(json.dumps({"report_commit": "9d9caff11fd6f9ba4d542755b6c55b3e95efc69a", "input_sha256": hashes}, indent=2) + "\n")
    print("Verified six-method coverage, terminal summaries, common starts and curve horizons; generated four vector figures.")

if __name__ == "__main__":
    main()
