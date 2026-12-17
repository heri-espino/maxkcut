"""Figure-only, SHA-verified three-benchmark ASC median-convergence dashboard.

Read the immutable E038 and E058 NumPy reporting arrays and the compact 36-path
E061 artifact. Do not run an optimizer or modify historical figures/statistics.
Biq Mac is normalized to an *ex post pilot-observed best*, not a public reference.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FormatStrFormatter, LogFormatterMathtext, NullLocator
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "papers" / "applied-soft-computing"
G = PAPER / "generated"
SNAP = ROOT / "results" / "snap" / "experiment058-rank100" / "dashboard"
FIGURES = PAPER / "figures"
NAMES = ("GW", "KMeansNM", "HS", "CHS", "PHS32", "PHS96")
METHODS = ("gw", "kmeansnm", "random-sweep", "centroid-sweep",
           "parallel-sweep32", "parallel-sweep96")
GRAPHS = ("g05_100.0", "pm1d_100.0", "t2g10_5555")
BESTS = {"g05_100.0": 1428.0, "pm1d_100.0": 337.0, "t2g10_5555": 6033914.0}
# Terminal values independently printed in the successful native Windows run.
EXPECTED = {
    "g05_100.0": ((1422, 1415, 1425, 1424, 1428, 1428),
                  (1424, 1420, 1428, 1428, 1428, 1428)),
    "pm1d_100.0": ((329, 314, 336, 334, 336, 337),
                   (330, 323, 335, 336, 336, 336)),
    "t2g10_5555": ((5912366, 5858655, 5960674, 6033914, 6033914, 6033914),
                   (5980560, 5912366, 6033914, 6033914, 6033914, 6033914)),
}
SOURCE_RUN = 50081481935
SOURCE_COMMIT = "53d8a52df5800f805fef5d0f27716a50a41313f7"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_frozen_arrays():
    palette_receipt = read_json(G / "paper-palette-provenance.json")
    colors = palette_receipt["colors"]
    gpath = G / "wall-curves.npz"
    spath = SNAP / "benchmark_wall_ns.npz"
    assert digest(gpath) == palette_receipt["source_hashes"][
        "papers/applied-soft-computing/generated/wall-curves.npz"]
    for label, path in (("gset", gpath), ("snap", spath)):
        assert digest(path) == read_json(
            ROOT / "results" / "experiment059-wilcoxon" /
            (label + "-figure-style.json"))["source_sha256"]
    with np.load(gpath, allow_pickle=False) as data:
        gx = np.array(data["grid"], dtype=np.float64) / 1e9
        gy = np.array(data["median"], dtype=np.float64)
        np.testing.assert_allclose(gy, np.median(data["graphmedian"], axis=1),
                                   atol=1e-9, rtol=0)
    with np.load(spath, allow_pickle=False) as data:
        sx = np.array(data["x"], dtype=np.float64)
        sy = np.array(data["median"], dtype=np.float64)
        np.testing.assert_allclose(sy, np.median(data["quality"], axis=0),
                                   atol=1e-9, rtol=0)
    for x, y in ((gx, gy), (sx, sy)):
        assert x[0] == 0 and np.all(np.diff(x) > 0)
        assert y.shape == (6, len(x)) and np.all(np.isfinite(y))
    return colors, (gx, gy), (sx, sy), {
        str(gpath.relative_to(ROOT)): digest(gpath),
        str(spath.relative_to(ROOT)): digest(spath),
    }


def load_biq_pilot(folder: Path):
    manifest_path = folder / "manifest.json"
    manifest = read_json(manifest_path)
    settings = manifest["settings"]
    assert manifest["complete"] is True and not manifest["failures"]
    assert manifest["protocol"] == "experiment061-biqmac-pilot-v1"
    assert manifest["source_commit"] == SOURCE_COMMIT
    assert manifest["expected"] == len(manifest["records"]) == 36
    assert settings["starts"] == 2
    assert settings["patience_directions"] == settings["patience_parallel_batches"] == 300
    assert settings["max_rounds"] == 5000
    actual = {(r["graph"], int(r["start"]), r["method"]): r
              for r in manifest["records"]}
    assert len(actual) == 36
    assert set(actual) == {(g, s, m) for g in GRAPHS for s in (0, 1) for m in METHODS}
    # Validate the actual raw instrumented paths against archived compact SHA256.
    paths = {}
    checked_hashes = {}
    for g in GRAPHS:
        for start in (0, 1):
            for i, method in enumerate(METHODS):
                receipt = actual[g, start, method]
                assert receipt["family"] == ("g05" if g.startswith("g05") else
                      "pm1d" if g.startswith("pm1d") else "t2g")
                assert receipt["best_cut"] == EXPECTED[g][start][i]
                local = folder / receipt["file"]
                assert local.is_file() and local.name == f"{g}-{start:02d}-{method}.npz"
                checked_hashes[local.name] = digest(local)
                assert checked_hashes[local.name] == receipt["file_sha256"]
                with np.load(local, allow_pickle=False) as data:
                    wall = np.array(data["wall_ns"], dtype=np.int64)
                    best = np.array(data["best"], dtype=np.float64)
                    cut = np.array(data["cut"], dtype=np.float64)
                    directions = np.array(data["directions"], dtype=np.int64)
                    reason = str(data["reason"])
                assert wall.ndim == best.ndim == 1
                assert len(wall) == len(best) == len(cut) == len(directions) >= 2
                assert wall[0] == directions[0] == 0
                assert np.all(np.diff(wall) >= 0) and np.all(np.diff(directions) >= 0)
                assert np.all(np.diff(best) >= -1e-8)
                np.testing.assert_allclose(best, np.maximum.accumulate(cut),
                                           atol=1e-8, rtol=0)
                assert abs(best[0] - receipt["initial_cut"]) < 1e-8
                assert best[-1] == EXPECTED[g][start][i] and reason != "incomplete"
                paths[g, start, method] = (wall, best)
    for g in GRAPHS:
        assert max(paths[g, s, m][1][-1] for s in (0, 1)
                   for m in METHODS) == BESTS[g]
        for s in (0, 1):
            initial = [paths[g, s, m][1][0] for m in METHODS]
            assert len(set(initial)) == 1, (g, s, "unpaired initial cut")
    # The source timestamps are measured nanoseconds, not a constructed step grid.
    events = np.unique(np.concatenate([
        wall[wall > 0] for wall, _ in paths.values()]))
    assert len(events) and np.all(np.diff(events) > 0)
    left = float(10 ** math.floor(math.log10(float(events[0]) / 1e9)))
    # Add the shared t=0 cut only at the positive display boundary, never shift time.
    times = np.r_[left, events / 1e9]
    qualities = np.empty((6, len(times)))
    for i, method in enumerate(METHODS):
        per_graph = []
        for g in GRAPHS:
            per_start = []
            for start in (0, 1):
                wall, best = paths[g, start, method]
                j = np.searchsorted(wall, np.rint(times*1e9).astype(np.int64),
                                    side="right") - 1
                j = np.maximum(j, 0)
                per_start.append(100 * best[j] / BESTS[g])
            per_graph.append(np.median(per_start, axis=0))
        qualities[i] = np.median(per_graph, axis=0)
    # For each method the last step is the median over three per-graph medians
    # of two terminal starts. No graph is duplicated as a new independent unit.
    for i, method in enumerate(METHODS):
        terminal = np.median([
            np.median([100 * paths[g, start, method][1][-1] / BESTS[g]
                       for start in (0, 1)]) for g in GRAPHS])
        np.testing.assert_allclose(qualities[i, -1], terminal, atol=1e-10, rtol=0)
    assert np.all(np.diff(qualities, axis=1) >= -1e-9)
    assert np.isfinite(qualities).all() and (qualities <= 100 + 1e-9).all()
    return times, qualities, {
        "run_id": SOURCE_RUN,
        "source_commit": SOURCE_COMMIT,
        "graph_names": list(GRAPHS),
        "starts": 2,
        "methods": list(NAMES),
        "reference_kind": "ex_post_maximum_observed_among_36_pilot_paths",
        "best_observed_cut_per_graph": BESTS,
        "manifest_sha256": digest(manifest_path),
        "compact_sha256": checked_hashes,
        "original_archive_sha256": manifest["original_tar_sha256"],
        "positive_completion_events": int(len(events)),
        "initial_display_anchor_seconds": left,
        "maximum_measured_wall_seconds": float(events[-1]) / 1e9,
        "terminal_median_pilot_best_quality_percent": qualities[:, -1].tolist(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", type=Path, required=True)
    args = parser.parse_args()
    colors, gset, snap, source_hashes = load_frozen_arrays()
    bx, by, pilot_receipt = load_biq_pilot(args.pilot)
    plt.rcParams.update({
        "font.family": "STIXGeneral", "mathtext.fontset": "stix",
        "pdf.fonttype": 42, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": False,
    })
    fig, axes = plt.subplots(1, 3, figsize=(7.20, 2.65))
    fig.subplots_adjust(left=.075, right=.988, bottom=.29, top=.78, wspace=.39)
    panels = (
        ("(a) G-set | 71 graphs, 30 starts", *gset, (1e-5, 10),
         (90., 98.), np.arange(90., 99., 2.), "%.0f",
         "Median reference\nquality (%)"),
        ("(b) SNAP | 14 graphs, 1 start", *snap, (.1, 1000),
         (100., 100.25), np.linspace(100., 100.25, 6), "%.2f",
         "Median reference\nquality (%)"),
        ("(c) Biq Mac pilot | 3 graphs, 2 starts", bx, by,
         (float(bx[0]), float(bx[-1])),
         (max(0., math.floor(float(by.min()) - 1)), 100.25),
         None, "%.0f", "Median pilot-best\nquality (%)"),
    )
    for ax, (heading, x, y, xlim, ylim, yticks, yfmt, ylabel) in zip(axes, panels):
        assert x.ndim == 1 and y.shape == (6, len(x))
        assert xlim[0] > 0 and xlim[1] > xlim[0]
        if ax == axes[2]:
            positive_x = x
            positive_y = y
        else:
            positive_x = x[x > 0]
            positive_y = y[:, x > 0]
        for i, method in enumerate(NAMES):
            ax.step(positive_x, positive_y[i], where="post",
                    label=method, color=colors[method], linewidth=1.25)
            np.testing.assert_array_equal(ax.lines[-1].get_ydata(), positive_y[i])
            np.testing.assert_array_equal(ax.lines[-1].get_xdata(), positive_x)
        lo_dec = math.ceil(math.log10(xlim[0]) - 1e-12)
        hi_dec = math.floor(math.log10(xlim[1]) + 1e-12)
        ticks = 10.0 ** np.arange(lo_dec, hi_dec + 1)
        ax.set_xscale("log")
        ax.xaxis.set_major_locator(FixedLocator(ticks))
        ax.xaxis.set_major_formatter(LogFormatterMathtext(base=10))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.yaxis.set_minor_locator(NullLocator())
        if yticks is not None:
            ax.yaxis.set_major_locator(FixedLocator(yticks))
        ax.yaxis.set_major_formatter(FormatStrFormatter(yfmt))
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.spines["left"].set_position(("outward", 5))
        ax.spines["bottom"].set_position(("outward", 5))
        ax.spines["left"].set_bounds(*ylim)
        ax.spines["bottom"].set_bounds(*xlim)
        for side in ("left", "bottom"):
            ax.spines[side].set_linewidth(.8)
        ax.tick_params(which="major", direction="out", length=3, width=.8,
                       pad=2, labelsize=6.8)
        ax.set_title(heading, fontsize=8.3, pad=8)
        ax.set_xlabel("Elapsed rounding time (s)", fontsize=8, labelpad=5)
        ax.set_ylabel(ylabel, fontsize=7.6, labelpad=4)
        ax.grid(False)
        assert len(ax.lines) == 6 and not ax.collections
    legend = fig.legend(*axes[0].get_legend_handles_labels(), ncol=6,
                        loc="upper center", bbox_to_anchor=(.5, .985),
                        fontsize=8, frameon=False, handlelength=1.5,
                        columnspacing=1.1, borderaxespad=0)
    fig.canvas.draw()
    assert legend.get_window_extent(fig.canvas.get_renderer()).y0 > max(
        ax.get_window_extent(fig.canvas.get_renderer()).y1 for ax in axes)
    FIGURES.mkdir(parents=True, exist_ok=True)
    stem = FIGURES / "three-benchmark-median-dashboard"
    for ext in ("pdf", "png"):
        fig.savefig(str(stem) + "." + ext, dpi=300)
    plt.close(fig)
    receipt = {
        "protocol": "asc-three-cohort-median-dashboard-v1",
        "no_optimization_rerun": True,
        "time_basis": "actual measured elapsed rounding seconds, post-completion steps",
        "gset_and_snap_original_source_arrays_unchanged": True,
        "gset_graphs": 71, "gset_starts": 30,
        "snap_reference_graphs": 14, "snap_starts": 1,
        "gset_xlim": [1e-5, 10.], "snap_xlim": [.1, 1000.],
        "biqmac": pilot_receipt,
        "normalized_cohorts_not_pooled": True,
        "method_palette": colors,
        "source_sha256": source_hashes,
        "figure_pdf_sha256": digest(Path(str(stem) + ".pdf")),
        "figure_png_sha256": digest(Path(str(stem) + ".png")),
    }
    out = ROOT / "results" / "experiment061-biqmac" / "paper-dashboard"
    out.mkdir(parents=True, exist_ok=True)
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n",
                                      encoding="utf-8")
    print("PASS three-panel paper dashboard; 71 G-set, 14 SNAP reference graphs,",
          "3 Biq Mac pilot graphs, 36 SHA-verified Biq Mac paths")
    print("Biq Mac terminal median quality:", dict(zip(NAMES, by[:, -1])))


if __name__ == "__main__":
    main()
