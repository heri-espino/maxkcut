"""Experiment045: memory-calibrated, common-rank EVA factors for five SNAP graphs.

The rank is selected once, before any factor is computed, as the largest common
integer rank that satisfies the documented RAM and disk budgets for all five
graphs. Factors are computed sequentially by the existing single-threaded E042
Numba EVA implementation. No rank fallback or dependency upgrade is permitted.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import platform
import shutil
import time
from pathlib import Path

import numpy as np
import psutil
from scipy import sparse
from threadpoolctl import threadpool_limits

import experiment042_snap as e42
import experiment042_eva as eva_numba
from experiment042_eva import load_eva_factor

CONFIG = Path("configs/experiment045-snap.json")
EXPECTED_RUNNER = "action-runner-maxkut"


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 2**20), b""):
            h.update(block)
    return h.hexdigest()


def source_identity():
    files = [
        CONFIG,
        Path("environment-eva045.yml"),
        Path("scripts/experiment045_eva.py"),
        Path("scripts/experiment042_snap.py"),
        Path("scripts/experiment042_eva.py"),
        Path("src/maxkcut/eva.py"),
    ]
    missing = [str(p) for p in files if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Missing source files for experiment identity: {missing}")
    import scipy
    import numba
    import h5py

    return {
        "protocol": read_json(CONFIG)["protocol"],
        "sources": {p.as_posix(): sha256_file(p) for p in files},
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "numba": numba.__version__,
        "h5py": h5py.__version__,
        "psutil": psutil.__version__,
        "machine": platform.node(),
        "runner_name": os.environ.get("RUNNER_NAME"),
    }


def factor_bytes(spec, rank: int) -> int:
    return int(spec["n"]) * int(rank) * 8


def required_ram_bytes(spec, rank: int, cfg) -> int:
    mem = cfg["memory"]
    dense = factor_bytes(spec, rank)
    return (
        int(mem["factor_overhead_multiplier"] * dense)
        + int(mem["per_vertex_overhead_bytes"]) * int(spec["n"])
        + int(mem["per_edge_overhead_bytes"]) * int(spec["m"])
        + int(mem["fixed_ram_overhead_bytes"])
    )


def required_disk_bytes(specs, rank: int, cfg) -> int:
    """All final compressed checkpoints plus one atomic temporary checkpoint."""
    sizes = [factor_bytes(spec, rank) for spec in specs]
    if not sizes:
        return int(cfg["memory"]["disk_reserve_bytes"])
    temp = max(sizes) * float(cfg["memory"]["checkpoint_temporary_factor_multiplier"])
    return int(sum(sizes) + temp + int(cfg["memory"]["disk_reserve_bytes"]))


def rank_fits(specs, rank: int, ram_budget: int, free_disk: int, cfg) -> bool:
    return (
        all(required_ram_bytes(spec, rank, cfg) <= ram_budget for spec in specs)
        and required_disk_bytes(specs, rank, cfg) <= free_disk
    )


def choose_common_rank(specs, available_ram: int, free_disk: int, cfg) -> dict:
    mem = cfg["memory"]
    if available_ram < int(mem["min_available_ram_bytes"]):
        raise MemoryError(
            f"Only {available_ram / 2**30:.2f} GiB RAM is available; "
            f"minimum is {int(mem['min_available_ram_bytes']) / 2**30:.2f} GiB."
        )
    ram_budget = min(
        int(mem["max_process_rss_bytes"]),
        int(float(mem["available_ram_fraction"]) * available_ram),
    )
    lo, hi = 1, min(int(spec["n"]) for spec in specs)
    best = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        if rank_fits(specs, mid, ram_budget, free_disk, cfg):
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    if best < 1:
        minimum_disk = required_disk_bytes(specs, 1, cfg)
        raise MemoryError(
            "No common positive rank fits the current resource budget. "
            f"RAM budget={ram_budget / 1e9:.2f} GB; free disk={free_disk / 1e9:.2f} GB; "
            f"minimum disk estimate={minimum_disk / 1e9:.2f} GB."
        )
    plans = []
    for spec in specs:
        plans.append({
            "graph": spec["name"],
            "n": int(spec["n"]),
            "m": int(spec["m"]),
            "rank": best,
            "factor_bytes": factor_bytes(spec, best),
            "estimated_ram_bytes": required_ram_bytes(spec, best, cfg),
        })
    return {
        "rank": best,
        "rule": cfg["rank_selection"]["rule"],
        "available_ram_bytes_at_selection": int(available_ram),
        "free_disk_bytes_at_selection": int(free_disk),
        "ram_budget_bytes": int(ram_budget),
        "estimated_total_disk_bytes": required_disk_bytes(specs, best, cfg),
        "max_process_rss_bytes": int(mem["max_process_rss_bytes"]),
        "minimum_available_ram_bytes": int(mem["min_available_ram_bytes"]),
        "available_ram_fraction": float(mem["available_ram_fraction"]),
        "graph_plans": plans,
    }


def load_or_select_rank(root: Path, specs, cfg, identity: dict) -> dict:
    path = root / "rank-selection.json"
    if path.exists():
        saved = read_json(path)
        if saved.get("source_identity") != identity:
            raise RuntimeError(
                "Frozen rank selection belongs to different code/environment. "
                "Do not silently reuse or replace it; create a new experiment revision."
            )
        selection = saved["selection"]
        available = int(psutil.virtual_memory().available)
        free_disk = int(shutil.disk_usage(root).free)
        if available < int(cfg["memory"]["min_available_ram_bytes"]):
            raise MemoryError("Current available RAM is below the protected minimum.")
        current_budget = min(
            int(cfg["memory"]["max_process_rss_bytes"]),
            int(float(cfg["memory"]["available_ram_fraction"]) * available),
        )
        if any(required_ram_bytes(s, int(selection["rank"]), cfg) > current_budget for s in specs):
            raise MemoryError(
                "Current available RAM no longer supports the frozen rank. "
                "No automatic rank reduction is allowed."
            )
        remaining = [
            s for s in specs
            if not (root / s["name"] / "factor.json").is_file()
        ]
        if required_disk_bytes(remaining, int(selection["rank"]), cfg) > free_disk:
            raise OSError("Current free disk no longer supports the remaining frozen-rank factors.")
        return saved

    available = int(psutil.virtual_memory().available)
    free_disk = int(shutil.disk_usage(root).free)
    selection = choose_common_rank(specs, available, free_disk, cfg)
    saved = {
        "protocol": cfg["protocol"],
        "source_identity": identity,
        "selection": selection,
        "created_unix": time.time(),
        "git_commit": os.environ.get("GITHUB_SHA"),
    }
    write_json(path, saved)
    return saved


def copy_small_file(source: Path, destination: Path):
    if source.is_file():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def factor_one(spec, rank: int, root: Path, identity: dict, selection: dict, cfg, summary: Path):
    name = spec["name"]
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    checkpoint = folder / "eva.npz"
    checkpoint_identity = folder / "eva-identity.json"
    factor_meta_path = folder / "factor.json"
    log_path = folder / "eva-sweeps.jsonl"

    available = int(psutil.virtual_memory().available)
    if available < int(cfg["memory"]["min_available_ram_bytes"]):
        raise MemoryError(
            f"{name}: available RAM {available / 2**30:.2f} GiB is below the protected reserve."
        )
    ram_budget = min(
        int(cfg["memory"]["max_process_rss_bytes"]),
        int(float(cfg["memory"]["available_ram_fraction"]) * available),
    )
    estimate = required_ram_bytes(spec, rank, cfg)
    if estimate > ram_budget:
        raise MemoryError(
            f"{name}: estimated RAM {estimate / 1e9:.2f} GB exceeds current budget "
            f"{ram_budget / 1e9:.2f} GB; rank remains frozen at {rank}."
        )

    if factor_meta_path.exists():
        saved = read_json(factor_meta_path)
        if (
            saved.get("identity") != identity
            or int(saved.get("rank", -1)) != rank
            or not checkpoint.is_file()
            or sha256_file(checkpoint) != saved.get("factor_sha256")
        ):
            raise RuntimeError(f"{name}: completed factor exists but failed identity/SHA verification.")
        print(f"{name}: verified existing completed rank-{rank} factor; skipping.", flush=True)
        result = saved
        status = "verified_existing"
    else:
        # Reuse only byte-verified graph files from E041 when present; otherwise download.
        e42.reuse_graph_files(spec, folder, root)
        adjacency, graph_meta = e42.fetch_graph(spec, folder)

        expected_identity = {
            "source_identity": identity,
            "rank": int(rank),
            "graph_csr_sha256": graph_meta["csr_file_sha256"],
            "seed": int(cfg["eva"]["seed"]),
            "tolerance": float(cfg["eva"]["tolerance"]),
            "dtype": cfg["eva"]["dtype"],
        }
        if checkpoint_identity.exists():
            if read_json(checkpoint_identity) != expected_identity:
                raise RuntimeError(f"{name}: checkpoint identity mismatch; refusing incompatible resume.")
        else:
            if checkpoint.exists():
                raise RuntimeError(f"{name}: checkpoint exists without identity receipt; refusing unsafe resume.")
            write_json(checkpoint_identity, expected_identity)

        eva_numba.vector_objective = e42.chunked_objective
        process = psutil.Process(os.getpid())
        peak_rss = 0
        minimum_available = available
        samples = 0

        def on_sweep(state):
            nonlocal peak_rss, minimum_available, samples
            rss = int(process.memory_info().rss)
            avail = int(psutil.virtual_memory().available)
            peak_rss = max(peak_rss, rss)
            minimum_available = min(minimum_available, avail)
            samples += 1
            record = {
                **state,
                "process_rss_bytes": rss,
                "system_available_ram_bytes": avail,
                "sample_unix": time.time(),
            }
            with log_path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
            if rss > int(cfg["memory"]["max_process_rss_bytes"]):
                raise MemoryError(
                    f"{name}: process RSS exceeded the hard "
                    f"{cfg['memory']['max_process_rss_bytes'] / 1e9:.1f} GB limit."
                )
            if avail < int(cfg["memory"]["min_available_ram_bytes"]):
                raise MemoryError(
                    f"{name}: system available RAM fell below the protected reserve."
                )
            if int(state["sweeps"]) % int(cfg["eva"]["checkpoint_every"]) == 0:
                print(
                    f"{name}: sweep={state['sweeps']} objective={state['objective']:.8f} "
                    f"elapsed={state['elapsed_seconds']:.1f}s "
                    f"RSS={rss / 1e9:.2f}GB available={avail / 1e9:.2f}GB",
                    flush=True,
                )
                e42.check_space(folder)

        with threadpool_limits(limits=1):
            vectors, state = eva_numba.solve_eva_numba(
                adjacency,
                rank=int(rank),
                tolerance=float(cfg["eva"]["tolerance"]),
                max_sweeps=int(cfg["eva"]["max_sweeps"]),
                seed=int(cfg["eva"]["seed"]),
                checkpoint_path=checkpoint,
                checkpoint_every=int(cfg["eva"]["checkpoint_every"]),
                on_sweep=on_sweep,
                time_target_seconds=float(cfg["eva"]["time_target_seconds"]),
            )

        exact_objective = float(e42.chunked_objective(adjacency, vectors))
        if not np.isclose(
            exact_objective, float(state["objective"]), rtol=1e-8, atol=1e-5
        ):
            raise ArithmeticError(f"{name}: final objective audit failed.")
        if vectors.shape != (int(spec["n"]), int(rank)):
            raise AssertionError(f"{name}: incorrect factor shape {vectors.shape}.")
        max_norm_error = 0.0
        for start in range(0, len(vectors), 8192):
            block = vectors[start:start + 8192]
            if not np.isfinite(block).all():
                raise FloatingPointError(f"{name}: nonfinite factor values.")
            error = np.max(np.abs(np.linalg.norm(block, axis=1) - 1.0))
            max_norm_error = max(max_norm_error, float(error))
        if max_norm_error > 1e-6:
            raise ArithmeticError(f"{name}: unit-vector audit failed ({max_norm_error}).")

        factor_sha = sha256_file(checkpoint)
        result = {
            "graph": name,
            "n": int(spec["n"]),
            "m": int(spec["m"]),
            "rank": int(rank),
            "factor_shape": list(vectors.shape),
            "dtype": "float64",
            "factor_bytes_uncompressed": factor_bytes(spec, rank),
            "factor_file": str(checkpoint),
            "factor_sha256": factor_sha,
            "graph": graph_meta,
            "identity": identity,
            "eva": state,
            "exact_objective_audit": exact_objective,
            "max_unit_norm_error": max_norm_error,
            "estimated_required_ram_bytes": estimate,
            "peak_process_rss_bytes": max(peak_rss, int(process.memory_info().rss)),
            "minimum_available_ram_bytes": min(
                minimum_available, int(psutil.virtual_memory().available)
            ),
            "memory_samples": samples,
            "stop_reason": (
                "converged" if state["converged"]
                else "time_target" if float(state["elapsed_seconds"]) >= float(cfg["eva"]["time_target_seconds"])
                else "sweep_limit"
            ),
        }
        write_json(factor_meta_path, result)
        status = "computed"

    # Keep only compact provenance in the Git-tracked summary; large factors stay on this runner.
    copy_small_file(factor_meta_path, summary / name / "factor.json")
    copy_small_file(folder / "graph.json", summary / name / "graph.json")
    copy_small_file(checkpoint_identity, summary / name / "eva-identity.json")
    copy_small_file(log_path, summary / name / "eva-sweeps.jsonl")
    return {
        "graph": name,
        "rank": int(rank),
        "status": status,
        "factor_sha256": result["factor_sha256"],
        "sweeps": int(result.get("eva", {}).get("sweeps", 0)),
        "objective": float(result.get("exact_objective_audit", result.get("eva", {}).get("objective", float("nan")))),
        "elapsed_seconds": float(result.get("eva", {}).get("elapsed_seconds", 0.0)),
        "converged": bool(result.get("eva", {}).get("converged", False)),
        "peak_process_rss_bytes": int(result.get("peak_process_rss_bytes", 0)),
    }


def run(archive: Path, summary: Path):
    if os.environ.get("RUNNER_NAME") != EXPECTED_RUNNER:
        raise RuntimeError(
            f"Wrong runner: expected {EXPECTED_RUNNER!r}, "
            f"got {os.environ.get('RUNNER_NAME')!r}."
        )
    cfg = read_json(CONFIG)
    specs = cfg["graphs"]
    archive.mkdir(parents=True, exist_ok=True)
    summary.mkdir(parents=True, exist_ok=True)
    identity = source_identity()
    frozen = load_or_select_rank(archive, specs, cfg, identity)
    selection = frozen["selection"]
    rank = int(selection["rank"])
    write_json(summary / "rank-selection.json", frozen)

    # Largest estimated-memory graph first; all factorization remains serial.
    ordered = sorted(
        specs,
        key=lambda s: required_ram_bytes(s, rank, cfg),
        reverse=True,
    )
    results, failures = [], []
    write_json(summary / "run-summary.json", {
        "protocol": cfg["protocol"],
        "runner": EXPECTED_RUNNER,
        "rank": rank,
        "status": "running",
        "results": [],
        "failures": [],
    })
    for spec in ordered:
        try:
            remaining = [
                s for s in specs
                if not (archive / s["name"] / "factor.json").is_file()
            ]
            free_disk = int(shutil.disk_usage(archive).free)
            disk_need = required_disk_bytes(remaining, rank, cfg)
            if disk_need > free_disk:
                raise OSError(
                    f"Remaining factors need an estimated {disk_need / 1e9:.2f} GB "
                    f"of free disk; only {free_disk / 1e9:.2f} GB is available."
                )
            row = factor_one(spec, rank, archive, identity, selection, cfg, summary)
            results.append(row)
        except Exception as exc:
            failure = {
                "graph": spec["name"],
                "exception": type(exc).__name__,
                "message": str(exc),
            }
            failures.append(failure)
            print(f"FAILED {spec['name']}: {type(exc).__name__}: {exc}", flush=True)
            # Preserve partial logs and graph/checkpoint provenance even on failure.
            folder = archive / spec["name"]
            copy_small_file(folder / "graph.json", summary / spec["name"] / "graph.json")
            copy_small_file(folder / "eva-identity.json", summary / spec["name"] / "eva-identity.json")
            copy_small_file(folder / "eva-sweeps.jsonl", summary / spec["name"] / "eva-sweeps.jsonl")
        finally:
            gc.collect()
        write_json(summary / "run-summary.json", {
            "protocol": cfg["protocol"],
            "runner": EXPECTED_RUNNER,
            "rank": rank,
            "status": "partial" if failures else "running",
            "results": results,
            "failures": failures,
        })

    final = {
        "protocol": cfg["protocol"],
        "runner": EXPECTED_RUNNER,
        "rank": rank,
        "rank_selection": selection,
        "status": "complete" if not failures and len(results) == len(specs) else "partial",
        "results": results,
        "failures": failures,
        "archive_root": str(archive),
        "completed_unix": time.time(),
    }
    write_json(summary / "run-summary.json", final)
    print(json.dumps(final, indent=2), flush=True)
    if failures or len(results) != len(specs):
        raise RuntimeError("Experiment045 produced partial factor coverage; inspect run-summary.json.")
    return final


def test():
    cfg = read_json(CONFIG)
    specs = cfg["graphs"]
    assert len(specs) == 5
    assert len({s["name"] for s in specs}) == 5
    # The user-reported 47 GB available gives a common rank near 1.7k,
    # provided the disk reserve is also satisfied.
    plan = choose_common_rank(specs, 47_000_000_000, 1_000_000_000_000, cfg)
    assert plan["rank"] == 1689, plan["rank"]
    assert all(x["rank"] == plan["rank"] for x in plan["graph_plans"])
    assert required_ram_bytes(specs[3], plan["rank"], cfg) <= plan["ram_budget_bytes"]
    assert not rank_fits(specs, plan["rank"] + 1, plan["ram_budget_bytes"], 1_000_000_000_000, cfg)
    assert required_disk_bytes(specs, plan["rank"], cfg) < 1_000_000_000_000

    # Preserve and retest the already validated sparse MATLAB v5/v7.3 loader.
    e42.test_mat_loaders()
    adjacency = sparse.csr_matrix(np.ones((9, 9)) - np.eye(9))
    rng = np.random.default_rng(45)
    vectors, state = eva_numba.solve_eva_numba(
        adjacency,
        rank=4,
        seed=2026,
        max_sweeps=2,
        checkpoint_every=1,
        time_target_seconds=1000,
    )
    assert vectors.shape == (9, 4)
    assert np.isclose(e42.chunked_objective(adjacency, vectors), state["objective"], rtol=1e-8, atol=1e-5)
    print("PASS Experiment045 rank planner, sparse MATLAB loaders, and EVA checkpoint smoke test.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("test", "run"))
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    if args.stage == "test":
        test()
    else:
        if args.archive is None or args.summary is None:
            parser.error("run requires --archive and --summary")
        run(args.archive, args.summary)
