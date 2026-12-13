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
    complementary_figures()
    print("Verified six-method coverage, terminal summaries, common starts and curve horizons; generated six vector figures.")

def complementary_figures():
    """Plot published paired contrasts and stopping sensitivity without new trials."""
    pairs = read(SOURCE / "comparisons/paired_comparisons.csv")
    comparisons = [("random-sweep","gw"), ("centroid-sweep","random-sweep"),
                   ("parallel-sweep32","random-sweep"), ("parallel-sweep96","random-sweep"),
                   ("parallel-sweep96","centroid-sweep"), ("parallel-sweep96","parallel-sweep32"),
                   ("parallel-sweep96","gw")]
    lookup = {(row["method_a"],row["method_b"]): row for row in pairs}
    names = dict(zip(METHODS,LABELS))
    estimates = []
    for a,b in comparisons:
        row = lookup.get((a,b))
        if row is not None:
            val,lo,hi = [float(row[k]) for k in ("mean_difference_pp","ci_low","ci_high")]
        else:
            row = lookup[(b,a)]
            val,lo,hi = [-float(row[k]) for k in ("mean_difference_pp","ci_high","ci_low")]
        assert lo <= val <= hi
        estimates.append((names[a]+" - "+names[b],val,lo,hi))
    fig,ax = plt.subplots(figsize=(6.4,3.4),layout="constrained")
    y = np.arange(len(estimates))
    vals = np.array([e[1] for e in estimates])
    ax.errorbar(vals,y,xerr=[vals-np.array([e[2] for e in estimates]),np.array([e[3] for e in estimates])-vals],
                fmt="o",color="#285b80",capsize=3)
    ax.axvline(0,color="0.4",lw=.8)
    ax.set(yticks=y,yticklabels=[e[0] for e in estimates],xlabel="Paired mean difference (percentage points)")
    ax.invert_yaxis()
    fig.savefig(HERE/"figures/six-paired-contrasts.pdf")
    plt.close(fig)
    rows = read(SOURCE/"comparisons/patience_summary.csv")
    fig,axes = plt.subplots(1,2,figsize=(6.4,3.5),layout="constrained")
    for j,m in enumerate(METHODS):
        g=sorted((r for r in rows if r["method"]==m),key=lambda r:int(r["patience"]))
        assert len(g)==9 and int(g[-1]["patience"])==300
        x=np.array([int(r["patience"]) for r in g])
        q=np.array([float(r["mean_quality"]) for r in g])
        t=np.array([float(r["mean_seconds"]) for r in g])
        axes[0].plot(x,q,marker=".",ms=3,ls=STYLES[j],color=COLORS[j],label=LABELS[j])
        axes[1].plot(t,q,marker=".",ms=3,ls=STYLES[j],color=COLORS[j])
    axes[0].set(xscale="log",xlabel="Patience (attempts or batches)",ylabel="Mean reference quality (%)")
    axes[1].set(xscale="log",xlabel="Mean elapsed search time (s)",ylabel="Mean reference quality (%)")
    axes[0].legend(fontsize=7,ncol=2,loc="lower right")
    fig.savefig(HERE/"figures/six-stopping-sensitivity.pdf")
    plt.close(fig)

if __name__ == "__main__":
    main()
