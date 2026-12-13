"""Experiment047 dashboards and numerical summaries from audited 48-start trajectories."""
from __future__ import annotations

import argparse
import csv
import json
import zipfile
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from experiment047_rounding import METHODS, digest, graph_spec, read
from experiment047_eva import recommended_rank
from experiment043_snap_report import weights, eval_path

METHOD_LABELS = {
    "gw": "GW",
    "random-sweep": "Hyperplane Sweep",
    "kmeansnm": "K-MeansNM",
    "centroid-sweep": "Centroid-HS",
}


def write_csv(path, rows):
    if not rows:
        return
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def load_rounding_artifacts(root):
    cfg = read("configs/experiment047-snap.json")
    data = {}
    manifests = []
    for manifest_path in sorted(Path(root).glob("*/manifest.json")):
        manifest = read(manifest_path)
        manifests.append(manifest)
        graph = manifest["graph"]
        assert manifest["arm"] == "recommended"
        assert {"graph": graph, "start": manifest["start"], "end": manifest["end"]} in cfg["shards"]
        factor = manifest["factor"]
        assert factor["rank"] == recommended_rank(graph_spec(graph)["n"])
        assert factor["storage"] == graph_spec(graph)["storage"]
        expected = {
            (start, method)
            for start in range(manifest["start"], manifest["end"])
            for method in METHODS
        }
        observed = set()
        for row in manifest["records"]:
            assert row["graph"] == graph and row["arm"] == "recommended"
            assert row["eva_rank"] == factor["rank"]
            assert row["storage"] == factor["storage"]
            assert row["factor_sha256"] == factor["factor_sha256"]
            key = (int(row["start"]), row["method"])
            assert key not in observed
            observed.add(key)
            compact_path = manifest_path.parent / row["path"]
            assert digest(compact_path) == row["sha256"]
            with np.load(compact_path, allow_pickle=False) as stored:
                compact = {name: stored[name] for name in stored.files}
            assert np.all(np.diff(compact["cut"]) >= -1e-8)
            assert compact["cut"][0] == row["initial_cut"]
            assert compact["cut"][-1] == row["best_cut"]
            assert int(compact["attempt"][-1]) == row["attempts"]
            data[(graph, row["method"], int(row["start"]))] = (row, compact)
        assert observed == expected, f"{graph}: incomplete shard manifest"
    assert len({json.dumps(m["identity"], sort_keys=True) for m in manifests}) <= 1

    names = [spec["name"] for spec in cfg["graphs"]]
    complete = []
    for graph in names:
        if all((graph, method, start) in data for method in METHODS for start in range(48)):
            for start in range(48):
                initial = {
                    data[(graph, method, start)][0]["initial_cut"]
                    for method in METHODS
                }
                factors = {
                    data[(graph, method, start)][0]["factor_sha256"]
                    for method in METHODS
                }
                assert len(initial) == 1, f"{graph}/{start}: methods did not share initial cut"
                assert len(factors) == 1, f"{graph}/{start}: factor changed across methods"
            complete.append(graph)
    return data, manifests, complete


def main(artifacts: Path, factor_manifests: Path, output: Path):
    output.mkdir(parents=True, exist_ok=True)
    data, manifests, complete = load_rounding_artifacts(artifacts)
    names = [spec["name"] for spec in read("configs/experiment047-snap.json")["graphs"]]
    expected_trajectories = len(names) * 48 * len(METHODS)
    coverage = {
        "complete_graphs": complete,
        "missing_graphs": [name for name in names if name not in complete],
        "completed_trajectories": len(data),
        "expected_trajectories": expected_trajectories,
        "complete": len(data) == expected_trajectories and len(complete) == len(names),
    }
    (output / "coverage.json").write_text(json.dumps(coverage, indent=2), encoding="utf-8")
    (output / "rounding_vm_manifest.json").write_text(
        json.dumps(manifests, indent=2), encoding="utf-8"
    )
    if Path(factor_manifests).exists():
        factor_summary = Path(factor_manifests) / "run-summary.json"
        if factor_summary.exists():
            (output / "eva_factor_summary.json").write_text(
                factor_summary.read_text(encoding="utf-8"), encoding="utf-8"
            )
        plan = Path(factor_manifests) / "resource-plan.json"
        if plan.exists():
            (output / "eva_resource_plan.json").write_text(
                plan.read_text(encoding="utf-8"), encoding="utf-8"
            )

    per_start = [value[0] for value in data.values()]
    write_csv(output / "per_start.csv", per_start)
    if not complete:
        print("Partial coverage only; no complete-graph inferential reports generated.", flush=True)
        return

    summary = []
    for graph in complete:
        for method in METHODS:
            rows = [data[(graph, method, start)][0] for start in range(48)]
            for metric in ("best_cut", "cut100s", "cut1000"):
                values = np.asarray([row[metric] for row in rows], dtype=np.float64)
                bootstrap = weights(48, 2000, 4601)
                low, high = np.quantile(bootstrap @ values, [0.025, 0.975])
                summary.append({
                    "graph": graph,
                    "method": method,
                    "method_label": METHOD_LABELS[method],
                    "rank": rows[0]["eva_rank"],
                    "storage": rows[0]["storage"],
                    "metric": metric,
                    "reference": rows[0]["reference"],
                    "normalization": (
                        "literature_reference" if rows[0]["reference"] is not None
                        else "edge_count"
                    ),
                    "mean": float(values.mean()),
                    "mean_ci_low": float(low),
                    "mean_ci_high": float(high),
                    "median": float(np.median(values)),
                    "q25": float(np.quantile(values, 0.25)),
                    "q75": float(np.quantile(values, 0.75)),
                    "best": float(values.max()),
                    "mean_wall_seconds": float(np.mean([row["wall_seconds"] for row in rows])),
                    "mean_cpu_seconds": float(np.mean([row["cpu_seconds"] for row in rows])),
                    "median_attempts": float(np.median([row["attempts"] for row in rows])),
                })
    write_csv(output / "per_graph.csv", summary)

    # Pointwise trajectories: mean with graph-bootstrap 95% CI and median with IQR.
    for axis, scale, grid in (
        ("attempt", 1, np.arange(1001, dtype=np.float64)),
        ("wall_ns", 1e9, np.unique(np.r_[
            0, np.geomspace(0.001, 100, 200), np.linspace(0, 100, 101)
        ])),
        ("cpu_ns", 1e9, np.unique(np.r_[
            0, np.geomspace(0.001, 100, 200), np.linspace(0, 100, 101)
        ])),
    ):
        for statistic in ("mean", "median"):
            pdf_path = output / f"Experiment047_{axis}_{statistic}.pdf"
            with PdfPages(pdf_path) as pdf:
                for graph in complete:
                    spec = graph_spec(graph)
                    reference = spec.get("reference")
                    denominator = int(reference) if reference is not None else int(spec["m"])
                    normalization = (
                        "% of literature reference" if reference is not None
                        else "% of graph edges cut (no verified literature reference)"
                    )
                    fig, axes = plt.subplots(2, 2, figsize=(11.7, 8.3), layout="constrained")
                    reference_note = (
                        f"reference={int(reference):,}" if reference is not None
                        else f"no verified reference; denominator=m={int(spec['m']):,}"
                    )
                    fig.suptitle(
                        f"{graph} | {statistic} | recommended rank "
                        f"{recommended_rank(spec['n'])} | {spec['storage']} | "
                        f"48 paired starts | {reference_note}"
                    )
                    for method, ax in zip(METHODS, axes.flat):
                        paths = [
                            data[(graph, method, start)][1]
                            for start in range(48)
                        ]
                        trajectories = np.asarray([
                            eval_path(path["cut"], path[axis] / scale, grid)
                            * 100.0 / denominator
                            for path in paths
                        ])
                        if statistic == "mean":
                            center = trajectories.mean(axis=0)
                            low, high = np.quantile(
                                weights(48, 2000, 4602) @ trajectories,
                                [0.025, 0.975],
                                axis=0,
                            )
                        else:
                            center = np.median(trajectories, axis=0)
                            low, high = np.quantile(trajectories, [0.25, 0.75], axis=0)
                        line, = ax.step(
                            grid, center, where="post",
                            label=METHOD_LABELS[method],
                        )
                        ax.fill_between(
                            grid, low, high, step="post",
                            alpha=0.16, color=line.get_color(),
                        )
                        ax.axhline(100, color="black", linestyle="--", linewidth=0.7)
                        ax.set(
                            title=METHOD_LABELS[method],
                            xlabel=axis.replace("_ns", " seconds"),
                            ylabel=normalization,
                        )
                        ax.grid(alpha=0.2)
                        ax.legend(fontsize=8)
                    pdf.savefig(fig)
                    plt.close(fig)

    with zipfile.ZipFile(output / "compact_paths.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(Path(artifacts).rglob("*")):
            if path.is_file() and path.suffix in (".npz", ".json"):
                archive.write(path, path.relative_to(artifacts).as_posix())
    print(
        f"Experiment047: {len(data)}/{expected_trajectories} trajectories; "
        f"complete graphs={complete}",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--factor-manifests", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    main(args.artifacts, args.factor_manifests, args.output)
