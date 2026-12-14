"""Render the two evaluation-budget dashboards from archived six-method curves.

Both panels use identical recorded coordinates, incumbent statistics and bands,
through 100,000 evaluations. The log panel excludes zero, which is undefined
on a true logarithmic axis. No interpolation, new search or recalculation.
"""
from pathlib import Path
import argparse
import csv
import shutil
import json
import hashlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator

ROOT = Path(__file__).resolve().parent
LABELS = ("GW", "KMeansNM", "HS", "CHS", "PHS32", "PHS96")
METHODS = ("gw", "kmeansnm", "random-sweep", "centroid-sweep",
           "parallel-sweep32", "parallel-sweep96")
from paper_palette import COLORS, STYLES, AWESOMEFIGURES_COMMIT
HORIZON = 100_000
SELECTED_MEAN = "C-25-50-75-95-mean"
SELECTED_LEVELS = (25, 50, 75, 95)

def selected_mean(x, center, bands, output=ROOT / "figures", verify_only=False):
    """Render the approved fan levels using the current publication palette.

    If the numerical source changes, regenerate all fan alternatives before selecting a
    replacement. Never silently revert to a single 95% mean band.
    """
    folder = ROOT / "figures" / "fan-chart-options"
    source = ROOT / "generated" / "evaluations-curves.npz"
    receipt = json.loads((folder / "provenance.json").read_text())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == receipt["source_npz_sha256"]
    assert tuple(receipt["variants"]["C-25-50-75-95"]) == SELECTED_LEVELS
    assert receipt["mean_95_reconciled"] and receipt["median_50_reconciled"]
    keep = x <= HORIZON
    with np.load(folder/"fan-bands.npz", allow_pickle=False) as z:
        assert tuple(z["methods"]) == METHODS
        np.testing.assert_array_equal(z["grid"], x[keep])
        np.testing.assert_allclose(z["mean"], center[:,keep], rtol=0, atol=1e-10)
        k = int(np.flatnonzero(z["levels"]==95)[0])
        np.testing.assert_allclose(z["mean_bands"][:,k], bands[:,:,keep], rtol=0, atol=1e-9)
    output.mkdir(parents=True, exist_ok=True)
    if not verify_only:
        from plot_evaluation_fan_options import figure
        with np.load(folder/"fan-bands.npz",allow_pickle=False) as z:
            fig=figure(z["grid"],z["mean"],z["mean_bands"],"mean",SELECTED_LEVELS)
        for ext in ("pdf","png"):
            fig.savefig(output/("six-evaluations-mean."+ext),dpi=600 if ext=="png" else 300,bbox_inches="tight",pad_inches=.06)
        plt.close(fig)
    else:
        for ext in ("pdf","png"):
            assert (output/("six-evaluations-mean."+ext)).is_file()

def plot_dashboard(x, center, bands, stat, output=ROOT / "figures"):
    x, center, bands = map(np.asarray, (x, center, bands))
    assert stat in ("mean", "median")
    assert x.ndim == 1 and x[0] == 0 and np.all(np.diff(x) > 0)
    assert center.shape == (6, len(x)) and bands.shape == (6, 2, len(x))
    assert np.isfinite(center).all() and np.isfinite(bands).all()
    assert np.all(bands[:, 0] <= bands[:, 1])
    assert HORIZON in x and 1 in x
    assert np.all(np.diff(center, axis=1) >= -1e-8)
    if stat == "mean":
        selected_mean(x, center, bands, output)
        return
    mask = x <= HORIZON
    x, center, bands = x[mask], center[:, mask], bands[:, :, mask]
    assert x[-1] == HORIZON
    ymin = min(float(bands.min()), float(center.min()))
    ymax = max(float(bands.max()), float(center.max()))
    pad = .025 * (ymax-ymin)
    with plt.rc_context({"font.family": "STIXGeneral", "mathtext.fontset": "stix",
                         "font.size": 11, "axes.labelsize": 11,
                         "axes.titlesize": 11.5, "legend.fontsize": 10,
                         "pdf.fonttype": 42, "axes.spines.top": False,
                         "axes.spines.right": False}):
        fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.65), sharey=True)
        fig.subplots_adjust(left=.085, right=.984, top=.885, bottom=.245, wspace=.10)
        for ax, log in zip(axes, (False, True)):
            keep = x > 0 if log else np.ones(len(x), dtype=bool)
            xx = x[keep]
            for i, name in enumerate(LABELS):
                ax.fill_between(xx, bands[i, 0, keep], bands[i, 1, keep],
                                step="post", color=COLORS[i], alpha=.10, linewidth=0)
                ax.step(xx, center[i, keep], where="post", color=COLORS[i],
                        lw=1.45, linestyle=STYLES[i], label=name)
                # Numerical identity of both views on their shared positive domain.
                np.testing.assert_array_equal(ax.lines[-1].get_xdata(), xx)
                np.testing.assert_array_equal(ax.lines[-1].get_ydata(), center[i, keep])
            ax.set_xscale("log" if log else "linear")
            ax.set_xlim(1 if log else 0, HORIZON)
            ticks = [1,10,100,1000,10000,100000] if log else list(range(0,100001,20000))
            ax.xaxis.set_major_locator(FixedLocator(ticks))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda n, _: f"{n:,.0f}"))
            ax.xaxis.set_minor_locator(NullLocator())
            ax.tick_params(axis="x", labelsize=10)
            ax.set_title("(b) Semi-logarithmic scale" if log else "(a) Linear scale", pad=7)
            ax.set_ylim(ymin-pad, ymax+pad)
            ax.grid(False)
        axes[0].set_ylabel(stat.capitalize() + " reference quality (%)")
        assert axes[0].get_ylim() == axes[1].get_ylim()
        assert axes[0].get_xlim() == (0, HORIZON)
        assert axes[1].get_xlim() == (1, HORIZON)
        fig.supxlabel("Completed directions or Lloyd assignments", y=.135, fontsize=11)
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.5,.025),
                   ncol=6, frameon=False, columnspacing=1.2, handlelength=2.6)
        output.mkdir(parents=True, exist_ok=True)
        stem = "six-evaluations-" + stat
        fig.savefig(output / (stem+".pdf"), bbox_inches="tight", pad_inches=.06)
        fig.savefig(output / (stem+".png"), dpi=200, bbox_inches="tight", pad_inches=.06)
        plt.close(fig)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify-only', action='store_true', help='Validate the chosen figures without rewriting them')
    args = parser.parse_args()
    source = ROOT / "generated" / "evaluations-curves.npz"
    csv_path = ROOT / "generated" / "evaluations-curves.csv"
    prov = json.loads((ROOT/"generated"/"provenance.json").read_text())
    assert prov["trajectories"] == 12780 and len(prov["graphs"]) == 71
    assert prov["maxima"]["evaluations"] >= HORIZON
    with np.load(source, allow_pickle=False) as z:
        assert tuple(z["methods"]) == METHODS and len(z["graphs"]) == 71
        x, mean, ci, median, iqr = (z[k] for k in ("grid","mean","mean_ci","median","iqr"))
        with csv_path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 6 * len(x)
        for k, coord in enumerate(x):
            for i, label in enumerate(LABELS):
                r = rows[6*k+i]
                assert float(r["coordinate"]) == coord and r["method"] == label
                np.testing.assert_allclose(
                    [float(r[c]) for c in ("mean","ci_low","ci_high","median","iqr_low","iqr_high")],
                    [mean[i,k],ci[i,0,k],ci[i,1,k],median[i,k],iqr[i,0,k],iqr[i,1,k]], rtol=0,atol=1e-12)
        if args.verify_only:
            selected_mean(x, mean, ci, verify_only=True)
            for ext in ("pdf","png"):
                assert (ROOT/"figures"/("six-evaluations-median."+ext)).is_file()
        else:
            plot_dashboard(x,mean,ci,"mean")
            plot_dashboard(x,median,iqr,"median")
    receipt = dict(source_npz_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   source_csv_sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest(),
                   graphs=71, starts_per_graph=30, trajectories=12780,
                   horizon=HORIZON, linear_domain=[0,HORIZON], log_domain=[1,HORIZON],
                   shared_vertical_limits=True, palette=list(COLORS), awesomefigures_commit=AWESOMEFIGURES_COMMIT, solid_lines=True, markers=False, uncertainty="mean central 25/50/75/95% pointwise bootstrap fan; median unchanged IQR",
                   mean_selection=SELECTED_MEAN, mean_levels=list(SELECTED_LEVELS), median_levels=[50],
                   note="Right panel omits zero only; both panels use identical positive-budget coordinates.")
    receipt_path = ROOT/"generated"/"evaluation-dashboard-provenance.json"
    if args.verify_only:
        old = json.loads(receipt_path.read_text())
        assert old["source_npz_sha256"] == receipt["source_npz_sha256"]
        assert old["source_csv_sha256"] == receipt["source_csv_sha256"]
        assert old["mean_selection"] == SELECTED_MEAN and old["median_levels"] == [50]
        assert old["palette"] == list(COLORS) and old["solid_lines"] and not old["markers"]
    else:
        receipt_path.write_text(json.dumps(receipt,indent=2)+"\n")
    print("PASS: approved mean fan 25/50/75/95; median IQR; archived points and 100000 horizon.")

if __name__ == "__main__":
    main()
