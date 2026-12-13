"""Reproduce four manuscript convergence figures from the frozen G-set archive.
No solver, new rounding attempts or extrapolation. Run from any directory.
"""
import argparse
import csv
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = ROOT / "results/gset/experiment038-patience300/full/refined"
FIG = HERE / "figures"
DATA = HERE / "data"
FIG.mkdir(exist_ok=True)
DATA.mkdir(exist_ok=True)
METHODS = ("gw", "random-sweep", "kmeansnm", "centroid-sweep")
NAMES = ("GW", "HS", "KMeansNM", "CHS")
COLORS = ("#4477AA", "#228833", "#AA3377", "#CC6677")
STYLES = ("--", "-", ":", "-.")
plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix",
                     "font.size": 10.5, "axes.labelsize": 11, "legend.fontsize": 9,
                     "pdf.fonttype": 42, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": .18, "figure.dpi": 150})

def export(name, x, center, low, high):
    assert center.shape == low.shape == high.shape == (4, len(x))
    assert np.isfinite([center, low, high]).all()
    assert np.all(low <= high + 1e-9)
    assert np.all(np.diff(center, axis=1) >= -1e-8)
    assert np.all(np.diff(x) > 0)
    with (DATA / (name + ".csv")).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["method", "x", "center", "low", "high"])
        for k, m in enumerate(METHODS):
            writer.writerows(zip([m]*len(x), x, center[k], low[k], high[k]))
    fig, ax = plt.subplots(figsize=(6.4, 3.65), layout="constrained")
    for k, m in enumerate(NAMES):
        ax.fill_between(x, low[k], high[k], color=COLORS[k], alpha=.13, step="post", linewidth=0)
        ax.step(x, center[k], where="post", color=COLORS[k], lw=1.65, ls=STYLES[k], label=m)
    ax.set_xlim(x[0], x[-1])
    if name.startswith("seconds"):
        ax.set_xscale("symlog", linthresh=float(x[1]))
        ax.set_xlabel("Elapsed search time (seconds; symlog)")
    else:
        ax.set_xlabel("Post-initial attempts")
    ax.set_ylabel(("Mean" if name.endswith("mean") else "Median") + " reference quality (%)")
    ax.set_ylim(float(low.min())-.35, float(high.max())+.35)
    ax.legend(handles=ax.lines, labels=NAMES, loc="lower right", ncol=2,
              frameon=True, framealpha=.96)
    fig.savefig(FIG / (name + ".pdf"))
    fig.savefig(FIG / (name + ".png"), dpi=180)
    plt.close(fig)

def load_seconds(stat):
    path = ARCHIVE / "runtime" / ("seconds-" + stat) / "benchmark.csv"
    rows = list(csv.DictReader(path.open(newline="")))
    grouped = [[r for r in rows if r["method"] == m] for m in METHODS]
    x = np.array([float(r["seconds"]) for r in grouped[0]])
    for group in grouped:
        np.testing.assert_array_equal(x, [float(r["seconds"]) for r in group])
        assert int(group[-1]["finished_starts"]) == 2130
    return path, x, *[np.array([[float(r[col]) for r in group] for group in grouped])
                       for col in ("center", "low", "high")]

def main():
    path = ARCHIVE / "median/four_method_convergence.npz"
    with np.load(path, allow_pickle=False) as z:
        x = z["x"]
        assert tuple(z["methods"]) == METHODS
        assert len(z["graphs"]) == 71
        assert np.array_equal(x, np.arange(1851))
        mu, med = z["mean"], z["median"]
        assert mu.shape == med.shape == (71, 4, len(x))
        mean = mu.mean(axis=0)
        median = np.median(med, axis=0)
        np.testing.assert_allclose(mean, z["benchmark_mean"], atol=1e-10, rtol=0)
        np.testing.assert_allclose(median, z["benchmark_median"], atol=1e-10, rtol=0)
        q25, q75 = np.quantile(med, [.25,.75], axis=0)
        boot = np.random.default_rng(3801).integers(0, 71, (10000,71))
        weights = np.stack([np.bincount(row,minlength=71) for row in boot]) / 71
        ci = np.empty((4, 2, len(x)))
        # Bounded bootstrap workspace; same original resampling weights.
        for k in range(4):
            for j in range(0, len(x), 128):
                end = min(j+128, len(x))
                ci[k,:,j:end] = np.quantile(weights @ mu[:,k,j:end], [.025,.975], axis=0)
        np.testing.assert_allclose(ci[:,:,z["ci_indices"]], z["mean_ci"], atol=1e-9, rtol=0)
    export("attempt-mean", x, mean, ci[:,0], ci[:,1])
    export("attempt-median", x, median, q25, q75)
    inputs = [path]
    for stat, expected in (("mean", mean), ("median", median)):
        path, seconds, center, low, high = load_seconds(stat)
        assert len(seconds)==500 and seconds[0]==0
        np.testing.assert_allclose(seconds[-1],23.8098791,atol=1e-8,rtol=0)
        np.testing.assert_allclose(center[:,0],expected[:,0],atol=1e-9,rtol=0)
        np.testing.assert_allclose(center[:,-1],expected[:,-1],atol=1e-9,rtol=0)
        export("seconds-"+stat, seconds, center, low, high)
        inputs.append(path)
    provenance = {
        "source_commit": "4b6e621202ad928653c5c4d0e6b2b93d33edb408",
        "graphs": 71, "paired_starts":30, "methods": list(METHODS),
        "iteration_grid": len(x), "max_attempt": int(x[-1]),
        "elapsed_grid": len(seconds), "max_elapsed_seconds": float(seconds[-1]),
        "graph_bootstrap_draws":10000, "seed":3801,
        "input_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__, "matplotlib": matplotlib.__version__},
    }
    (DATA/"provenance.json").write_text(json.dumps(provenance,indent=2)+"\n")
    print("Verified all archived means/medians and iteration CI indices; four vector plots generated.")
def smoke_test():
    """Exercise the actual plotting code before any archived-data processing."""
    global FIG, DATA
    old_fig, old_data = FIG, DATA
    try:
        with tempfile.TemporaryDirectory() as tmp:
            FIG = DATA = Path(tmp)
            center = np.array([[91., 92., 93., 94.]] * 4)
            for name, x in (
                ("attempt-mean", np.arange(4)),
                ("attempt-median", np.arange(4)),
                ("seconds-mean", np.array([0., 1e-4, .1, 23.8])),
                ("seconds-median", np.array([0., 1e-4, .1, 23.8])),
            ):
                export(name, x, center, center-.4, center+.4)
                assert (FIG / (name + ".pdf")).read_bytes().startswith(b"%PDF-")
                assert (FIG / (name + ".png")).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            print("PASS: four legends, bands, linear/symlog axes, PDF and PNG rendering.")
    finally:
        FIG, DATA = old_fig, old_data

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()
    if args.smoke_test:
        smoke_test()
    else:
        main()
