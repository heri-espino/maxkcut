"""Experiment048: matched 48-start rounding on new recommended-rank EVA factors."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import psutil
from scipy import sparse
from threadpoolctl import threadpool_limits

import experiment033_raw_hyperplane_sweep as e33
import experiment038_patience300 as e38
import experiment047_eva as eva
import experiment048_trace as trace_module
import experiment043_snap as e43
from experiment038_prepared_sweep import prepare

CONFIG = Path("configs/experiment048-snap.json")
METHODS = tuple(eva.read_json(CONFIG)["rounding"]["methods"])
WORKERS_MAX = 24
EXPECTED_RUNNER = "action-runner-maxkut"
EXPECTED_COMPUTER = "PCAG103A-15"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 2**20), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def graph_spec(name):
    return next(spec for spec in read(CONFIG)["graphs"] if spec["name"] == name)


def check_space(path):
    free = shutil.disk_usage(path).free
    reserve = int(read(CONFIG)["memory"]["disk_reserve_bytes"])
    if free < reserve:
        raise RuntimeError(
            f"Less than the protected {reserve/2**30:.1f} GiB disk reserve remains; "
            "rounding stopped without deleting checkpoints."
        )


def identity():
    files = [
        CONFIG,
        Path("scripts/experiment048_rounding.py"),
        Path("scripts/experiment048_trace.py"),
        Path("scripts/experiment047_eva.py"),
        Path("scripts/experiment043_snap.py"),
        Path("scripts/experiment033_raw_hyperplane_sweep.py"),
        Path("scripts/experiment036_inertia_guided.py"),
        Path("scripts/experiment038_patience300.py"),
        Path("scripts/experiment038_prepared_sweep.py"),
        Path("src/maxkcut/eva_direct_rounding.py"),
        Path("src/maxkcut/objective.py"),
        Path("src/maxkcut/io.py"),
    ]
    return {
        "protocol": "experiment048-recommended-rank-patience50-v1",
        "sources": {p.as_posix(): e33.source_sha(p) for p in files},
        "factor_environment": eva.source_identity(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "machine": platform.node(),
    }


def factor_folder(root, name):
    archives = Path(root).parent.parent
    if graph_spec(name)["storage"] == "float64":
        return archives / "experiment043" / "snap-recommended-rank-v1" / name
    return archives / "experiment047" / "snap-remaining-ten-40gb-outofcore-v1" / name


def verify_factor(root, name, memory_guard=None):
    spec = graph_spec(name)
    folder = factor_folder(root, name)
    if not (folder / "factor.json").is_file():
        raise FileNotFoundError(f"{name}: prerequisite recommended-rank factor not yet frozen; do not recompute or lower rank")
    if spec["storage"] == "row_scaled_int16":
        meta = eva.verify_factor(folder, spec, eva.source_identity(), memory_guard=memory_guard)
    else:
        meta = read(folder / "factor.json")
        original_spec = {k:v for k,v in spec.items() if k != "storage"}
        assert meta["identity"] == e43.identity(), "E043 factor source/environment identity mismatch"
        assert meta["graph"]["spec"] == original_spec
        assert meta["graph"] == read(folder / "graph.json")
        assert digest(folder / "eva.npz") == meta["checkpoint_sha256"]
        assert digest(folder / "factor.npy") == meta["factor_sha256"]
        y = np.load(folder / "factor.npy", mmap_mode="r")
        assert y.shape == (spec["n"], meta["rank"]) and y.dtype == np.float64
        for lo in range(0, len(y), 1024):
            assert np.max(np.abs(np.linalg.norm(y[lo:lo+1024], axis=1)-1)) < 1e-6
            if memory_guard is not None: memory_guard()
        del y
        meta = {**meta, "storage":"float64", "factor_files":{"vectors":"factor.npy","scales":None},
                "factor_file_sha256":meta["factor_sha256"]}
    assert meta["rank"] == e43.recommended_rank(spec["n"])
    assert digest(folder / "source.mat") == meta["graph"]["source_sha256"]
    assert digest(folder / "graph.npz") == meta["graph"]["csr_file_sha256"]
    return folder, meta


def independent_score(adjacency, labels):
    return e43.independent_score(adjacency, labels)


def audit_trace(data, adjacency, initial_cut, patience=100, min_attempts=1000, budget_seconds=100):
    cuts, wall, cpu, intervals = (
        data[key] for key in ("cut", "wall_ns", "cpu_ns", "intervals")
    )
    assert len(cuts) == len(wall) == len(cpu) == len(intervals)
    assert cuts[0] == initial_cut and wall[0] == cpu[0] == 0
    assert np.isfinite(cuts).all()
    assert (np.diff(wall) >= 0).all() and (np.diff(cpu) >= 0).all()
    assert (intervals >= 1).all()
    assert (cuts >= 0).all() and (cuts <= adjacency.nnz // 2).all()
    record_idx = data["record_idx"]
    expected = np.flatnonzero(np.r_[True, np.diff(np.maximum.accumulate(cuts)) > e38.EPS])
    np.testing.assert_array_equal(record_idx, expected)
    assert len(record_idx) == len(data["record_labels"])
    for index, packed in zip(record_idx, data["record_labels"]):
        labels = np.unpackbits(packed)[:adjacency.shape[0]]
        assert independent_score(adjacency, labels) == cuts[index]
    reason = str(data["reason"])
    if reason == "joint_horizon":
        assert len(cuts) - 1 >= min_attempts
        assert wall[-1] >= int(budget_seconds * 1e9)
        assert len(cuts) - 1 - record_idx[-1] >= patience
    elif reason == "certified_optimum":
        assert cuts.max() == adjacency.nnz // 2
    elif reason != "stable":
        raise AssertionError(f"Unexpected stopping reason: {reason}")
    assert int(data["actual_wall_ns"]) >= wall[-1]
    assert int(data["actual_cpu_ns"]) >= cpu[-1]


def rngs(name, start):
    graph_index = [x["name"] for x in read(CONFIG)["graphs"]].index(name)
    return (
        np.random.default_rng(np.random.SeedSequence([2026, 41, graph_index, start, k]))
        for k in (0, 1)
    )


def load_factor_arrays(folder, meta):
    files = meta["factor_files"]
    vectors = np.load(folder / files["vectors"], mmap_mode="r")
    scales = (
        np.load(folder / files["scales"], mmap_mode="r")
        if files.get("scales") else None
    )
    return vectors, scales


def start_job(args):
    name, start, root, output, run_identity, factor_meta = args
    cfg = read(CONFIG)
    eva.configure_process_working_set_limit(int(cfg["memory"]["max_process_rss_bytes"]))
    process = psutil.Process(os.getpid())
    def memory_guard():
        return eva.check_process_memory(process, cfg)
    folder = factor_folder(root, name)
    destination = Path(root) / name / "starts" / f"{start:02d}"
    destination.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=1):
        adjacency = sparse.load_npz(folder / "graph.npz")
        vectors, scales = load_factor_arrays(folder, factor_meta)
        prepared = prepare(adjacency)
        memory_guard()
        e33.warmup()
        rows = []
        cfg = read(CONFIG)
        patience = int(cfg["rounding"]["stagnation_patience"])
        min_attempts = int(cfg["rounding"]["min_attempts"])
        budget_seconds = float(cfg["rounding"]["wall_budget_seconds"])
        for method_index in np.roll(np.arange(len(METHODS)), -(start % len(METHODS))):
            method_index = int(method_index)
            method = METHODS[method_index]
            km_rng, rng = rngs(name, start)
            normal = -e33.unit(km_rng.standard_normal((2, vectors.shape[1]))[0])
            initial_labels = (trace_module.project_rows(vectors, normal, memory_guard=memory_guard) > 0).astype(np.uint8)
            initial_cut = e33.score(prepared[1], initial_labels)
            result_path = destination / f"{method}.npz"
            metadata_path = result_path.with_suffix(".json")
            progress_path = result_path.with_suffix(".progress.npz")
            key = {
                "identity": run_identity,
                "graph": name,
                "start": start,
                "method": method,
                "factor_sha256": factor_meta["factor_sha256"],
                "graph_sha256": factor_meta["graph"]["csr_file_sha256"],
                "rank": factor_meta["rank"],
                "storage": factor_meta["storage"],
            }
            if metadata_path.is_file():
                saved = read(metadata_path)
                if saved.get("key") != key or saved.get("sha256") != digest(result_path):
                    raise ValueError(f"{name}/{start}/{method}: saved result identity mismatch")
                with np.load(result_path, allow_pickle=False) as archive:
                    data = {k: archive[k] for k in archive.files}
                audit_trace(data, adjacency, initial_cut, patience, min_attempts, budget_seconds)
            else:
                check_space(folder)
                # Compile the sweep kernel outside the measured trajectory.
                warm_km, warm_rng = rngs(name, start)
                warm_km.standard_normal((2, vectors.shape[1]))
                trace_module.trace(
                    adjacency, vectors, scales, normal, initial_labels, initial_cut,
                    warm_km, warm_rng, method_index, prepared,
                    certified=adjacency.nnz // 2, test_steps=1,
                    memory_guard=memory_guard,
                )
                data = trace_module.trace(
                    adjacency, vectors, scales, normal, initial_labels, initial_cut,
                    km_rng, rng, method_index, prepared,
                    certified=adjacency.nnz // 2,
                    budget_ns=int(budget_seconds * 1e9),
                    min_steps=min_attempts,
                    patience=patience,
                    progress=progress_path,
                    key=key,
                    memory_guard=memory_guard,
                )
                audit_trace(data, adjacency, initial_cut, patience, min_attempts, budget_seconds)
                assert str(data["reason"]) != "stable" or method_index == 2
                assert str(data["reason"]) != "joint_horizon" or method_index != 2
                e38.write_npz(result_path, data)
                write_json(metadata_path, {"key": key, "sha256": digest(result_path)})
                progress_path.unlink(missing_ok=True)

            cuts = data["cut"]
            wall = data["wall_ns"]
            cpu = data["cpu_ns"]
            record_idx = data["record_idx"]
            index_100s = max(0, min(len(cuts) - 1, int(np.searchsorted(
                wall, int(budget_seconds * 1e9), side="right"
            ) - 1)))
            index_2000 = min(int(min_attempts), len(cuts) - 1)
            compact_idx = np.unique(np.r_[0, min(1, len(cuts)-1), record_idx, len(cuts)-1])
            compact_path = Path(output) / f"{name}-{start:02d}-{method}.npz"
            compact_path.parent.mkdir(parents=True, exist_ok=True)
            e38.write_npz(compact_path, dict(
                cut=np.maximum.accumulate(cuts)[compact_idx],
                attempt=compact_idx,
                wall_ns=wall[compact_idx],
                cpu_ns=cpu[compact_idx],
            ))
            row = {
                "graph": name,
                "arm": "recommended",
                "start": start,
                "method": method,
                "n": int(adjacency.shape[0]),
                "m": int(adjacency.nnz // 2),
                "reference": (
                    None if factor_meta["graph"]["spec"].get("reference") is None
                    else int(factor_meta["graph"]["spec"]["reference"])
                ),
                "eva_rank": int(factor_meta["rank"]),
                "storage": factor_meta["storage"],
                "initial_cut": float(initial_cut),
                "best_cut": float(np.max(cuts)),
                "cut100s": float(np.maximum.accumulate(cuts)[index_100s]),
                "cut2000": float(np.maximum.accumulate(cuts)[index_2000]),
                "attempts": int(len(cuts) - 1),
                "intervals": int(data["intervals"][1:].sum()),
                "last_improvement": int(record_idx[-1]),
                "wall_seconds": float(data["actual_wall_ns"]) / 1e9,
                "cpu_seconds": float(data["actual_cpu_ns"]) / 1e9,
                "reason": str(data["reason"]),
                "path": compact_path.name,
                "sha256": digest(compact_path),
                "raw_path": result_path.relative_to(root).as_posix(),
                "raw_sha256": digest(result_path),
                "raw_metadata_sha256": digest(metadata_path),
                "factor_sha256": factor_meta["factor_sha256"],
            }
            rows.append(row)
            print(
                name, start, method, row["attempts"], row["best_cut"],
                row["reason"], flush=True,
            )
        return rows


def search(name, root, output, lo, hi):
    cfg = read(CONFIG)
    if {"graph": name, "start": lo, "end": hi} not in cfg["shards"]:
        raise ValueError("Requested rounding shard is not in the frozen protocol")
    cfg = read(CONFIG)
    eva.configure_process_working_set_limit(int(cfg["memory"]["max_process_rss_bytes"]))
    parent_process = psutil.Process(os.getpid())
    memory_guard = lambda: eva.check_process_memory(parent_process, cfg)
    folder, factor_meta = verify_factor(root, name, memory_guard=memory_guard)
    run_identity = identity()
    spec = graph_spec(name)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    check_space(folder)

    Path(root).mkdir(parents=True, exist_ok=True)
    available = int(psutil.virtual_memory().available)
    shared_factor = eva.factor_bytes(spec, factor_meta["storage"])
    shared_cache = min(
        shared_factor,
        int(cfg["memory"]["mapped_factor_working_set_bytes"]),
    )
    per_worker = (
        256 * int(spec["n"])
        + 160 * int(spec["m"])
        + 1024 * 2**20
    )
    ram_budget = min(
        int(cfg["memory"]["max_process_rss_bytes"]),
        int(float(cfg["memory"]["available_ram_fraction"]) * available),
    )
    # The mapped factor's resident cache is shared by workers. Count it once;
    # then budget each worker's graph/projection arrays separately.
    worker_budget = ram_budget - shared_cache
    if worker_budget < per_worker:
        raise MemoryError(
            f"{name}: not enough RAM for one out-of-core rounding worker; "
            f"available={available/1e9:.2f} GB, mapped factor cache={shared_cache/1e9:.2f} GB, "
            f"worker estimate={per_worker/1e9:.2f} GB."
        )
    workers = min(
        WORKERS_MAX,
        hi - lo,
        os.cpu_count() or 1,
        max(1, worker_budget // per_worker),
    )
    print(
        f"{name}: storage={factor_meta['storage']} rank={factor_meta['rank']} "
        f"RAM-aware workers={workers}/{WORKERS_MAX}; mapped-cache={shared_cache/1e9:.2f}GB; "
        f"available={available/1e9:.2f}GB",
        flush=True,
    )
    rows = []
    with ProcessPoolExecutor(max_workers=int(workers)) as pool:
        tasks = [
            pool.submit(start_job, (
                name, start, root, output, run_identity, factor_meta
            ))
            for start in range(lo, hi)
        ]
        for task in as_completed(tasks):
            rows.extend(task.result())
    if len(rows) != (hi - lo) * len(METHODS):
        raise AssertionError("Rounding shard produced incomplete method coverage")
    write_json(output / "manifest.json", {
        "identity": run_identity,
        "graph": name,
        "arm": "recommended",
        "start": lo,
        "end": hi,
        "workers": int(workers),
        "requested_workers": WORKERS_MAX,
        "archive_root": str(Path(root).resolve()),
        "factor": factor_meta,
        "records": rows,
    })


def test():
    from scipy import sparse

    rng = np.random.default_rng(46)
    dense = rng.normal(size=(17, 5))
    dense /= np.linalg.norm(dense, axis=1)[:, None]
    q = np.empty_like(dense, dtype=np.int16)
    scales = np.empty(len(dense), dtype=np.float32)
    for i in range(len(dense)):
        q[i], scales[i] = eva.encode_vector(dense[i])
    decoded = q.astype(np.float64) * scales.astype(np.float64)[:, None]
    assert np.max(np.abs(np.linalg.norm(decoded, axis=1) - 1)) < 2e-6
    normal = e33.unit(rng.standard_normal(5))
    tangent_raw = rng.standard_normal(5)
    tangent = e33.unit(tangent_raw - (tangent_raw @ normal) * normal)
    angular_error = np.arccos(np.clip(np.sum(dense * decoded, axis=1), -1.0, 1.0))
    assert float(angular_error.max()) < 1e-3
    assert np.array_equal(q @ normal > 0, decoded @ normal > 0)

    raw = np.triu(rng.integers(-3, 6, size=(17, 17)), 1)
    graph = sparse.csr_matrix(raw + raw.T, dtype=np.float64)
    prepared = prepare(graph)
    e33.warmup()
    for vectors, row_scales in ((dense, None), (q, scales)):
        for method_index in (0, 1, 2, 3):
            km_rng = np.random.default_rng(1)
            method_rng = np.random.default_rng(2)
            r = e33.unit(rng.standard_normal(5))
            x = (vectors @ r > 0).astype(np.uint8)
            cut = e33.score(prepared[1], x)
            data = trace_module.trace(
                graph, vectors, row_scales, r, x, cut,
                km_rng, method_rng, method_index, prepared,
                budget_ns=1, min_steps=4, patience=2, test_steps=4,
            )
            assert len(data["cut"]) >= 2
            assert np.all(np.diff(np.maximum.accumulate(data["cut"])) >= -1e-8)
    for k in (0,1,3):
        r = e33.unit(rng.standard_normal(5))
        x = (dense @ r > 0).astype(np.uint8)
        c = e33.score(prepared[1], x)
        d = trace_module.trace(graph,dense,None,r,x,c,np.random.default_rng(1),
            np.random.default_rng(2),k,prepared,budget_ns=0,min_steps=20,patience=1,test_steps=4)
        assert str(d["reason"]) == "test_steps" and len(d["cut"]) == 5
    cfg = read(CONFIG)
    assert len(cfg["graphs"]) == 15 and cfg["rounding"]["stagnation_patience"] == 50
    for spec in cfg["graphs"]:
        assert cfg["recommended_ranks"][spec["name"]] == e43.recommended_rank(spec["n"])
        assert sorted(i for sh in cfg["shards"] if sh["graph"]==spec["name"] for i in range(sh["start"],sh["end"])) == list(range(48))
    print("PASS E048 joint patience, full rank, 15-graph shard coverage and four rounding kernels.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("test", "round"))
    parser.add_argument("--graph")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--lo", type=int, default=0)
    parser.add_argument("--hi", type=int, default=48)
    args = parser.parse_args()
    if args.stage == "test":
        test()
    else:
        if args.graph is None or args.archive is None or args.output is None:
            parser.error("round requires --graph, --archive and --output")
        if graph_spec(args.graph)["storage"] == "float64":
            assert os.environ.get("RUNNER_NAME") == "PCAG103A-13", "Wrong E043 archive runner"
        else:
            assert os.environ.get("RUNNER_NAME") == EXPECTED_RUNNER
            assert os.environ.get("COMPUTERNAME") == EXPECTED_COMPUTER
        search(args.graph, args.archive, args.output, args.lo, args.hi)
