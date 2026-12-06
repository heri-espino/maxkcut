"""Experiment047: recommended-rank EVA for the ten previously unsolved graphs.

All ten remaining graphs use row-scaled int16 coordinates and positive
float32 row scales. EVA local fields, norms, objectives and acceptance
decisions accumulate in float64. The solver remains sequential Gauss-Seidel.
The five graphs already completed in Experiment043 are deliberately excluded.
"""
from __future__ import annotations

import argparse
import ctypes
import gc
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import psutil
from scipy import sparse
from threadpoolctl import threadpool_limits

import experiment042_snap as e42
import experiment042_eva as eva64

CONFIG = Path("configs/experiment047-snap.json")
EXPECTED_RUNNER = "action-runner-maxkut"
EXPECTED_COMPUTER = "PCAG103A-15"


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


def pair_sha256(*paths: Path) -> str:
    h = hashlib.sha256()
    for path in paths:
        h.update(path.name.encode("utf-8"))
        h.update(bytes.fromhex(sha256_file(path)))
    return h.hexdigest()


def recommended_rank(n: int) -> int:
    x = 2 * (int(n) + 1)
    p = math.isqrt(x)
    return p + int(p * p < x)


def source_identity():
    files = [
        CONFIG,
        Path("environment-eva047.yml"),
        Path("scripts/experiment047_eva.py"),
        Path("scripts/experiment042_snap.py"),
        Path("scripts/experiment042_eva.py"),
        Path("src/maxkcut/eva.py"),
    ]
    missing = [str(p) for p in files if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Missing source files for Experiment047 identity: {missing}")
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


LEGACY_SOURCE = Path("scripts/experiment047_eva_82ef589.py.txt")
EVA_SOURCE_KEY = "scripts/experiment047_eva.py"


def compatible_source_identity(recorded, expected):
    """Allow only the exact pre-repair EVA source, not arbitrary stale factors.

    The preserved Git blob is from run 47450244994 (82ef589). The repair
    changes process orchestration and Windows memory management, not the
    numerical kernel, rank, seed or configuration. All other identity fields
    must match exactly. Original factor receipts are never rewritten.
    """
    if recorded == expected:
        return True
    if not isinstance(recorded, dict) or not isinstance(expected, dict):
        return False
    if not LEGACY_SOURCE.is_file():
        return False
    old = LEGACY_SOURCE.read_bytes().replace(b"\r\n", b"\n")
    allowed = {hashlib.sha256(old).hexdigest(),
               hashlib.sha256(old.replace(b"\n", b"\r\n")).hexdigest()}
    previous_sources = recorded.get("sources", {})
    if previous_sources.get(EVA_SOURCE_KEY) not in allowed:
        return False
    current_sources = expected.get("sources", {})
    if EVA_SOURCE_KEY not in current_sources:
        return False
    normalized = {**recorded, "sources": {
        **previous_sources, EVA_SOURCE_KEY: current_sources[EVA_SOURCE_KEY]
    }}
    return normalized == expected


def factor_bytes(spec, precision: str) -> int:
    n, p = int(spec["n"]), recommended_rank(spec["n"])
    if precision == "float64":
        return n * p * 8
    if precision == "row_scaled_int16":
        return n * p * 2 + n * 4
    raise ValueError(f"Unknown storage precision: {precision}")


def required_ram_bytes(spec, precision: str, cfg) -> int:
    """Estimate resident RAM; the full recommended-rank factor is file-backed."""
    mem = cfg["memory"]
    mapped_cache = min(
        factor_bytes(spec, precision),
        int(mem["mapped_factor_working_set_bytes"]),
    )
    graph_workspace = (
        int(mem["per_vertex_overhead_bytes"]) * int(spec["n"])
        + int(mem["per_edge_overhead_bytes"]) * int(spec["m"])
        + int(mem["fixed_ram_overhead_bytes"])
    )
    return mapped_cache + graph_workspace


def resource_plan(spec, available_ram: int, free_disk: int, cfg) -> dict:
    precision = spec["storage"]
    rank = recommended_rank(spec["n"])
    ram = required_ram_bytes(spec, precision, cfg)
    budget = min(
        int(cfg["memory"]["max_process_rss_bytes"]),
        int(float(cfg["memory"]["available_ram_fraction"]) * available_ram),
    )
    return {
        "graph": spec["name"],
        "n": int(spec["n"]),
        "m": int(spec["m"]),
        "rank": rank,
        "rank_rule": cfg["rank_rule"],
        "storage": precision,
        "factor_bytes": factor_bytes(spec, precision),
        "mapped_factor_working_set_budget_bytes": min(
            factor_bytes(spec, precision),
            int(cfg["memory"]["mapped_factor_working_set_bytes"]),
        ),
        "estimated_ram_bytes": ram,
        "memory_mode": "npy_memmap_with_blockwise_access",
        "available_ram_bytes": int(available_ram),
        "ram_budget_bytes": budget,
        "free_disk_bytes": int(free_disk),
        "ram_ok": ram <= budget,
        "minimum_available_ram_bytes": int(cfg["memory"]["min_available_ram_bytes"]),
    }


def required_disk_bytes(specs, current_spec, cfg, completed_names=(), archive=None) -> int:
    # The working factor is also the final factor. Checkpoint state is a small
    # atomic JSON receipt, so no second full-size NPZ or replacement copy exists.
    # Account for partial memmap files already occupying disk after an interrupted
    # graph; otherwise a retry would double-count the same factor's disk space.
    completed = set(completed_names)
    remaining = 0
    for spec in specs:
        if spec["name"] in completed:
            continue
        expected = factor_bytes(spec, spec["storage"])
        remaining += expected
        if archive is not None:
            folder = Path(archive) / spec["name"]
            existing = sum(
                (folder / filename).stat().st_size
                for filename in ("factor_q16.npy", "factor_scale.npy")
                if (folder / filename).is_file()
            )
            remaining -= min(expected, existing)
    return int(max(0, remaining) + int(cfg["memory"]["disk_reserve_bytes"]))


def copy_verified_graph_from(source: Path, destination: Path, spec):
    names = ("source.mat", "graph.npz", "graph.json")
    if not all((source / name).is_file() for name in names):
        return False
    meta = read_json(source / "graph.json")
    if meta.get("spec") != spec:
        return False
    if sha256_file(source / "source.mat") != meta.get("source_sha256"):
        return False
    if sha256_file(source / "graph.npz") != meta.get("csr_file_sha256"):
        return False
    destination.mkdir(parents=True, exist_ok=True)
    for name in names:
        target = destination / name
        if not target.exists():
            try:
                os.link(source / name, target)
            except OSError:
                tmp = target.with_suffix(target.suffix + ".copying")
                shutil.copy2(source / name, tmp)
                os.replace(tmp, target)
        if sha256_file(target) != sha256_file(source / name):
            raise RuntimeError(f"Graph reuse copy failed SHA verification: {target}")
    return True


def prepare_graph(spec, folder: Path, archive: Path):
    # Prefer the graph already validated by the immediately preceding E045
    # run on this same VM; then use E041's local archive; otherwise download.
    old45 = (
        Path(os.environ["USERPROFILE"])
        / "maxkcut-archives" / "experiment045"
        / "snap-memory-calibrated-eva-v2" / spec["name"]
    )
    if not (folder / "graph.json").exists():
        copy_verified_graph_from(old45, folder, spec)
    if not (folder / "graph.json").exists():
        e42.reuse_graph_files(spec, folder, archive)
    adjacency, graph_meta = e42.fetch_graph(spec, folder)
    return adjacency, graph_meta


def save_npy_atomic(path: Path, array):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.npy")
    with tmp.open("wb") as stream:
        np.save(stream, array, allow_pickle=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def encode_vector(vector, qmax=32767):
    vector = np.asarray(vector, dtype=np.float64)
    maximum = float(np.max(np.abs(vector)))
    if not np.isfinite(maximum) or maximum <= 0:
        raise ValueError("Cannot quantize a zero or nonfinite vector")
    q = np.rint((vector / maximum) * qmax)
    q = np.clip(q, -qmax, qmax).astype(np.int16)
    norm_q = float(np.linalg.norm(q.astype(np.float64)))
    if not np.isfinite(norm_q) or norm_q <= 0:
        raise FloatingPointError("Quantized vector has zero norm")
    scale = np.float32(1.0 / norm_q)
    return q, scale


def trim_process_working_set():
    """Ask Windows to trim pageable/mapped pages after a block has completed."""
    if os.name == "nt":
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
        psapi.EmptyWorkingSet.restype = wintypes.BOOL
        if not psapi.EmptyWorkingSet(kernel32.GetCurrentProcess()):
            error = ctypes.get_last_error()
            raise OSError(error, "EmptyWorkingSet failed")
    else:
        # Linux CI has no large mapped factors; this is only a best-effort
        # allocator trim for local smoke tests.
        try:
            from ctypes.util import find_library
            libc = ctypes.CDLL(find_library("c") or None)
            if hasattr(libc, "malloc_trim"):
                libc.malloc_trim(0)
        except Exception:
            pass


def configure_process_working_set_limit(max_bytes: int):
    """Enforce the process hard working-set ceiling on Windows.

    The 32 GB RSS trim target is deliberately separate: check_process_memory()
    requests a trim above that soft threshold, while this API enforces the
    configured 40 GB hard maximum. Windows requires a positive minimum working
    set and QUOTA_LIMITS_HARDWS_MAX_ENABLE is 0x4 (not 0x2).
    """
    if os.name != "nt":
        return None

    max_bytes = int(max_bytes)
    minimum_bytes = min(1 << 20, max_bytes)
    if max_bytes < 13 * 4096 or minimum_bytes <= 0 or minimum_bytes > max_bytes:
        raise ValueError(f"Invalid Windows working-set range: {minimum_bytes=} {max_bytes=}")

    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.SetProcessWorkingSetSizeEx.argtypes = [
        wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD
    ]
    kernel32.SetProcessWorkingSetSizeEx.restype = wintypes.BOOL
    kernel32.GetProcessWorkingSetSizeEx.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.GetProcessWorkingSetSizeEx.restype = wintypes.BOOL

    hard_max_enable = 0x00000004
    handle = kernel32.GetCurrentProcess()
    ok = kernel32.SetProcessWorkingSetSizeEx(
        handle, minimum_bytes, max_bytes, hard_max_enable
    )
    if not ok:
        error = ctypes.get_last_error()
        raise OSError(
            error,
            "SetProcessWorkingSetSizeEx failed while applying the hard working-set ceiling",
        )

    actual_min = ctypes.c_size_t()
    actual_max = ctypes.c_size_t()
    actual_flags = wintypes.DWORD()
    ok = kernel32.GetProcessWorkingSetSizeEx(
        handle,
        ctypes.byref(actual_min),
        ctypes.byref(actual_max),
        ctypes.byref(actual_flags),
    )
    if not ok:
        error = ctypes.get_last_error()
        raise OSError(error, "Could not verify the Windows process working-set ceiling")

    if (
        actual_min.value <= 0
        or actual_min.value > actual_max.value
        or actual_max.value != max_bytes
        or not (actual_flags.value & hard_max_enable)
        or (actual_flags.value & 0x00000008)
    ):
        raise RuntimeError(
            "Windows did not retain the requested hard working-set maximum: "
            f"minimum={actual_min.value}, maximum={actual_max.value}, "
            f"flags=0x{actual_flags.value:08x}, requested_max={max_bytes}"
        )

    return {
        "minimum_bytes": int(actual_min.value),
        "maximum_bytes": int(actual_max.value),
        "flags": int(actual_flags.value),
    }


def check_process_memory(process, cfg, stats=None):
    mem = cfg["memory"]
    rss = int(process.memory_info().rss)
    available = int(psutil.virtual_memory().available)
    if rss > int(mem["rss_trim_target_bytes"]):
        trim_process_working_set()
        rss = int(process.memory_info().rss)
        available = int(psutil.virtual_memory().available)
    if stats is not None:
        stats["peak_rss"] = max(int(stats.get("peak_rss", 0)), rss)
        stats["minimum_available"] = min(
            int(stats.get("minimum_available", available)), available
        )
    if rss > int(mem["max_process_rss_bytes"]):
        raise MemoryError(
            f"Process RSS {rss/1e9:.2f} GB exceeds the hard "
            f"{mem['max_process_rss_bytes']/1e9:.1f} GB ceiling."
        )
    if available < int(mem["min_available_ram_bytes"]):
        raise MemoryError(
            f"System available RAM {available/2**30:.2f} GiB is below "
            f"the protected {mem['min_available_ram_bytes']/2**30:.1f} GiB reserve."
        )
    return rss, available


def flush_memmap(path: Path, array):
    if hasattr(array, "flush"):
        array.flush()
    with Path(path).open("rb+") as stream:
        os.fsync(stream.fileno())


def encode_initial_rows(q, scales, rng, block_rows: int, qmax: int, memory_guard=None):
    n, p = q.shape
    for lo in range(0, n, block_rows):
        hi = min(lo + block_rows, n)
        block = rng.random((hi - lo, p), dtype=np.float64)
        block /= np.linalg.norm(block, axis=1)[:, None]
        maxima = np.max(np.abs(block), axis=1)
        block /= maxima[:, None]
        block *= float(qmax)
        np.rint(block, out=block)
        np.clip(block, -qmax, qmax, out=block)
        qblock = block.astype(np.int16)
        norms = np.sqrt(np.einsum(
            "ij,ij->i", qblock.astype(np.float64), qblock.astype(np.float64)
        ))
        if np.any(norms <= 0) or not np.isfinite(norms).all():
            raise FloatingPointError("Invalid initial int16 rows")
        q[lo:hi] = qblock
        scales[lo:hi] = (1.0 / norms).astype(np.float32)
        if memory_guard is not None:
            memory_guard()


def independent_quantized_objective(adjacency, q, scales, edge_block=2048, memory_guard=None):
    """Independent COO/vectorized objective audit using bounded edge blocks."""
    upper = sparse.triu(adjacency, k=1, format="coo")
    total = 0.0
    for lo in range(0, len(upper.data), edge_block):
        hi = min(lo + edge_block, len(upper.data))
        i = upper.row[lo:hi]
        j = upper.col[lo:hi]
        w = upper.data[lo:hi]
        left = q[i].astype(np.float64)
        right = q[j].astype(np.float64)
        left *= scales[i].astype(np.float64)[:, None]
        right *= scales[j].astype(np.float64)[:, None]
        dots = np.einsum("ij,ij->i", left, right)
        total += float(0.5 * np.dot(w, 1.0 - dots))
        if memory_guard is not None:
            memory_guard()
    return total


def validate_quantized_rows(q, scales, tolerance=2e-6, block_rows=4096, memory_guard=None):
    if q.ndim != 2 or q.dtype != np.int16:
        raise ValueError("Quantized factor must be a two-dimensional int16 array")
    if scales.shape != (q.shape[0],) or scales.dtype != np.float32:
        raise ValueError("Row scales must be a float32 vector with one value per vertex")
    maximum_error = 0.0
    for lo in range(0, q.shape[0], block_rows):
        hi = min(lo + block_rows, q.shape[0])
        block = q[lo:hi].astype(np.float64)
        norms = np.sqrt(np.einsum("ij,ij->i", block, block))
        norms *= scales[lo:hi].astype(np.float64)
        if not np.isfinite(norms).all() or np.any(scales[lo:hi] <= 0):
            raise ValueError("Invalid quantized row or row scale")
        maximum_error = max(maximum_error, float(np.max(np.abs(norms - 1.0))))
        if memory_guard is not None:
            memory_guard()
    if maximum_error > tolerance:
        raise ArithmeticError(f"Quantized unit-row audit failed: {maximum_error}")
    return maximum_error


def _compiled_int16_kernels():
    from functools import lru_cache

    @lru_cache(maxsize=1)
    def build():
        from numba import njit

        @njit(cache=True)
        def sweep(indptr, indices, weights, q, scales, start, stop, min_cos):
            n, p = q.shape
            h = np.empty(p, dtype=np.float64)
            qnew = np.empty(p, dtype=np.int16)
            gain = 0.0
            for i in range(start, stop):
                for t in range(p):
                    h[t] = 0.0
                first, last = indptr[i], indptr[i + 1]
                if first == last:
                    continue
                for edge in range(first, last):
                    j = indices[edge]
                    w = weights[edge]
                    sj = float(scales[j])
                    for t in range(p):
                        h[t] += w * sj * float(q[j, t])
                norm_sq = 0.0
                maximum = 0.0
                old_scale = float(scales[i])
                old_dot = 0.0
                for t in range(p):
                    value = h[t]
                    norm_sq += value * value
                    if abs(value) > maximum:
                        maximum = abs(value)
                    old_dot += old_scale * float(q[i, t]) * value
                norm = np.sqrt(norm_sq)
                if norm < 1e-15 or maximum <= 0.0:
                    return gain, min_cos, i, i
                qnorm_sq = 0.0
                for t in range(p):
                    value = int(np.rint((-h[t] / maximum) * 32767.0))
                    if value > 32767:
                        value = 32767
                    elif value < -32767:
                        value = -32767
                    qnew[t] = np.int16(value)
                    qnorm_sq += value * value
                if qnorm_sq <= 0.0:
                    return gain, min_cos, i, i
                new_scale = np.float32(1.0 / np.sqrt(qnorm_sq))
                new_dot = 0.0
                cosine = 0.0
                stored_scale = float(new_scale)
                for t in range(p):
                    new_dot += stored_scale * float(qnew[t]) * h[t]
                    cosine += old_scale * float(q[i, t]) * stored_scale * float(qnew[t])
                if new_dot < old_dot:
                    for t in range(p):
                        q[i, t] = qnew[t]
                    scales[i] = new_scale
                    gain += 0.5 * (old_dot - new_dot)
                else:
                    cosine = 1.0
                if cosine > 1.0:
                    cosine = 1.0
                elif cosine < -1.0:
                    cosine = -1.0
                if cosine < min_cos:
                    min_cos = cosine
            return gain, min_cos, n, stop

        @njit(cache=True)
        def objective(indptr, indices, weights, q, scales, start, stop):
            total = 0.0
            n, p = q.shape
            for i in range(start, stop):
                si = float(scales[i])
                for edge in range(indptr[i], indptr[i + 1]):
                    j = indices[edge]
                    if j > i:
                        dot = 0.0
                        sj = float(scales[j])
                        for t in range(p):
                            dot += (si * float(q[i, t])) * (sj * float(q[j, t]))
                        total += 0.5 * weights[edge] * (1.0 - dot)
            return total

        return sweep, objective

    return build()


def write_q16_checkpoint(path: Path, q, scales, state, rng, in_progress=False):
    """Commit only a small state receipt; q/scales are the persistent memmaps."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not in_progress:
        flush_memmap(q.filename, q)
        flush_memmap(scales.filename, scales)
    payload = {
        **state,
        "rng_state": rng.bit_generator.state,
        "in_progress": bool(in_progress),
        "q_file": Path(q.filename).name,
        "scales_file": Path(scales.filename).name,
        "q_shape": list(q.shape),
        "q_dtype": str(q.dtype),
        "scales_dtype": str(scales.dtype),
    }
    write_json(path, payload)


def load_q16_checkpoint(path: Path, expected_identity, n: int, p: int, memory_guard=None):
    state = read_json(path)
    recorded = state.get("identity")
    if recorded != expected_identity:
        if not isinstance(recorded, dict):
            raise ValueError("Quantized EVA checkpoint identity mismatch")
        old_source = recorded.get("experiment_source_identity")
        new_source = expected_identity.get("experiment_source_identity")
        normalized = {**recorded, "experiment_source_identity": new_source}
        if normalized != expected_identity or not compatible_source_identity(old_source, new_source):
            raise ValueError("Quantized EVA checkpoint identity mismatch")
        # In-progress state still restarts from the frozen seed below.
        # For a valid committed checkpoint, the caller records old provenance.
        state["identity"] = expected_identity
    if state.get("in_progress"):
        return None, None, state
    qpath = path.parent / state.get("q_file", "")
    spath = path.parent / state.get("scales_file", "")
    if not qpath.is_file() or not spath.is_file():
        raise FileNotFoundError("Committed EVA state references missing memmap factor files")
    q = np.load(qpath, mmap_mode="r+")
    scales = np.load(spath, mmap_mode="r+")
    if q.shape != (n, p) or q.dtype != np.int16:
        raise ValueError("Quantized EVA memmap shape/dtype mismatch")
    if scales.shape != (n,) or scales.dtype != np.float32:
        raise ValueError("Quantized EVA scale memmap shape/dtype mismatch")
    validate_quantized_rows(q, scales, memory_guard=memory_guard)
    return q, scales, state


def chunked_quantized_objective(objective_kernel, adjacency, q, scales, block_rows, memory_guard=None):
    total = 0.0
    n = q.shape[0]
    for lo in range(0, n, block_rows):
        hi = min(lo + block_rows, n)
        total += float(objective_kernel(
            adjacency.indptr, adjacency.indices, adjacency.data,
            q, scales, lo, hi,
        ))
        if memory_guard is not None:
            memory_guard()
    return total


def solve_eva_int16(
    adjacency, *, rank, tolerance=1e-3, max_sweeps=10000, seed=2026,
    checkpoint_path=None, checkpoint_every=5, on_sweep=None,
    time_target_seconds=1200, block_rows=1024, sweep_block_rows=32768,
    source_identity=None, memory_guard=None,
):
    a = eva64._prepared_graph(adjacency)
    a.sort_indices()
    n = a.shape[0]
    p = int(rank)
    if not isinstance(rank, (int, np.integer)) or not 1 <= p <= n:
        raise ValueError("Invalid EVA rank")
    if tolerance <= 0 or max_sweeps < 1 or checkpoint_every < 1 or seed < 0:
        raise ValueError("Invalid EVA settings")
    if checkpoint_path is None:
        raise ValueError("Out-of-core EVA requires a persistent checkpoint state path")
    identity = eva64._identity(a, p, seed, tolerance)
    identity["algorithm"] = "eva-sequential-numba-row-scaled-int16-memmap-v1"
    identity["dtype"] = "int16+float32-row-scale/float64-accumulation"
    identity["experiment_source_identity"] = source_identity
    rng = np.random.default_rng(seed)
    checkpoint = Path(checkpoint_path)
    qpath = checkpoint.with_name("factor_q16.npy")
    spath = checkpoint.with_name("factor_scale.npy")
    elapsed_prior = 0.0
    sweep_kernel, objective_kernel = _compiled_int16_kernels()
    compile_start = time.monotonic()
    dummy_q = np.zeros((0, p), dtype=np.int16)
    dummy_s = np.empty(0, dtype=np.float32)
    sweep_kernel(a.indptr[:1], a.indices[:0], a.data[:0], dummy_q, dummy_s, 0, 0, 1.0)
    objective_kernel(a.indptr[:1], a.indices[:0], a.data[:0], dummy_q, dummy_s, 0, 0)
    compile_seconds = time.monotonic() - compile_start

    completed = 0
    state = None
    q = scales = None
    if checkpoint.is_file():
        q, scales, state = load_q16_checkpoint(checkpoint, identity, n, p, memory_guard)
        if q is not None:
            rng.bit_generator.state = state["rng_state"]
            completed = int(state["sweeps"])
            elapsed_prior = float(state.get("elapsed_seconds", 0.0))
            if state.get("converged") or completed >= max_sweeps or elapsed_prior >= time_target_seconds:
                return q, scales, {k: v for k, v in state.items()
                                   if k not in ("rng_state", "in_progress")}
        else:
            print(
                "An interrupted sweep was detected; discarding only the uncommitted "
                "memmap state and restarting this graph from its fixed seed.",
                flush=True,
            )
            q = scales = None

    if q is None:
        q = np.lib.format.open_memmap(
            qpath, mode="w+", dtype=np.int16, shape=(n, p)
        )
        scales = np.lib.format.open_memmap(
            spath, mode="w+", dtype=np.float32, shape=(n,)
        )
        rng = np.random.default_rng(seed)
        encode_initial_rows(q, scales, rng, block_rows, 32767, memory_guard)
        validate_quantized_rows(q, scales, memory_guard=memory_guard)
        if memory_guard is not None:
            memory_guard()
        objective = chunked_quantized_objective(
            objective_kernel, a, q, scales, sweep_block_rows, memory_guard
        )
        completed = 0
        state = {
            "identity": identity, "sweeps": 0, "converged": False,
            "objective": objective, "max_angle": None, "elapsed_seconds": 0.0,
            "compile_seconds": compile_seconds,
        }
        write_q16_checkpoint(checkpoint, q, scales, state, rng)

    started = time.monotonic()
    process = psutil.Process(os.getpid())
    for sweep_no in range(completed + 1, max_sweeps + 1):
        # The in-progress receipt prevents an interrupted in-place memmap sweep
        # from ever being mistaken for a valid prior checkpoint.
        write_q16_checkpoint(checkpoint, q, scales, {
            **state, "sweeps": sweep_no - 1
        }, rng, in_progress=True)
        lowest_cosine = 1.0
        delta = 0.0
        index = 0
        while index < n:
            stop = min(index + sweep_block_rows, n)
            added, lowest_cosine, zero_index, next_index = sweep_kernel(
                a.indptr, a.indices, a.data, q, scales,
                index, stop, lowest_cosine,
            )
            delta += added
            if zero_index < n:
                old_q = q[zero_index].astype(np.float64)
                old_scale = float(scales[zero_index])
                vector = rng.random(p, dtype=np.float64)
                vector /= np.linalg.norm(vector)
                new_q, new_scale = encode_vector(vector)
                cosine = old_scale * float(new_scale) * float(old_q @ new_q.astype(np.float64))
                q[zero_index] = new_q
                scales[zero_index] = new_scale
                lowest_cosine = min(lowest_cosine, float(np.clip(cosine, -1.0, 1.0)))
                index = zero_index + 1
            else:
                index = next_index
            if memory_guard is not None:
                memory_guard()

        objective = float(state["objective"]) + delta
        if objective < float(state["objective"]) - 1e-7 * max(1.0, abs(float(state["objective"]))):
            raise ArithmeticError("Quantized EVA objective decreased unexpectedly")
        max_angle = float(np.arccos(np.clip(lowest_cosine, -1.0, 1.0)))
        write_due = (
            sweep_no % checkpoint_every == 0 or max_angle < tolerance
            or sweep_no == max_sweeps
        )
        if write_due:
            exact = chunked_quantized_objective(
                objective_kernel, a, q, scales, sweep_block_rows, memory_guard
            )
            if not np.isclose(exact, objective, atol=2e-5, rtol=1e-8):
                raise ArithmeticError(
                    f"Quantized incremental objective disagrees with independent audit: "
                    f"{objective} vs {exact}"
                )
            objective = exact
        state = {
            "identity": identity,
            "sweeps": sweep_no,
            "converged": bool(max_angle < tolerance),
            "objective": objective,
            "max_angle": max_angle,
            "elapsed_seconds": elapsed_prior + time.monotonic() - started,
            "compile_seconds": compile_seconds,
        }
        if checkpoint is not None and write_due:
            write_q16_checkpoint(checkpoint, q, scales, state, rng)
        if on_sweep is not None:
            on_sweep(dict(state))
        if state["converged"] or (
            write_due and state["elapsed_seconds"] >= time_target_seconds
        ):
            break
    return q, scales, state

def verify_factor(folder: Path, spec, identity, memory_guard=None):
    meta_path = folder / "factor.json"
    meta = read_json(meta_path)
    rank = recommended_rank(spec["n"])
    recorded_identity = meta.get("identity")
    if not compatible_source_identity(recorded_identity, identity) or meta.get("rank") != rank:
        raise RuntimeError(f"{spec['name']}: factor identity/rank mismatch")
    if meta.get("storage") != spec["storage"]:
        raise RuntimeError(f"{spec['name']}: factor storage mismatch")
    # Internal receipts must agree with the original, unmodified identity.
    identity = recorded_identity
    solver_identity = meta.get("solver_identity", {})
    if solver_identity.get("source_identity") != identity:
        raise RuntimeError(f"{spec['name']}: solver source identity mismatch")
    eva_identity = meta.get("eva", {}).get("identity", {})
    if eva_identity.get("experiment_source_identity") != identity:
        raise RuntimeError(f"{spec['name']}: checkpoint source identity mismatch")
    graph_meta = read_json(folder / "graph.json")
    if graph_meta != meta.get("graph") or graph_meta.get("spec") != spec:
        raise RuntimeError(f"{spec['name']}: graph metadata mismatch")
    if sha256_file(folder / "source.mat") != graph_meta["source_sha256"]:
        raise RuntimeError(f"{spec['name']}: source MATLAB SHA mismatch")
    if sha256_file(folder / "graph.npz") != graph_meta["csr_file_sha256"]:
        raise RuntimeError(f"{spec['name']}: graph CSR SHA mismatch")
    files = meta["factor_files"]
    paths = [folder / files[k] for k in ("vectors", "scales") if files.get(k)]
    if meta["storage"] == "float64":
        path = folder / files["vectors"]
        if sha256_file(path) != meta["factor_file_sha256"]:
            raise RuntimeError(f"{spec['name']}: float64 factor SHA mismatch")
        y = np.load(path, mmap_mode="r")
        if y.shape != (spec["n"], rank) or y.dtype != np.float64:
            raise RuntimeError(f"{spec['name']}: float64 factor shape/dtype mismatch")
        max_error = 0.0
        for lo in range(0, len(y), 8192):
            err = np.max(np.abs(np.linalg.norm(y[lo:lo+8192], axis=1) - 1.0))
            max_error = max(max_error, float(err))
        if max_error > 1e-6:
            raise ArithmeticError(f"{spec['name']}: float64 unit-row audit failed")
        factor_sha = meta["factor_file_sha256"]
        storage = "float64"
    elif meta["storage"] == "row_scaled_int16":
        qpath, spath = folder / files["vectors"], folder / files["scales"]
        if sha256_file(qpath) != meta["factor_file_sha256s"]["vectors"]:
            raise RuntimeError(f"{spec['name']}: int16 factor SHA mismatch")
        if sha256_file(spath) != meta["factor_file_sha256s"]["scales"]:
            raise RuntimeError(f"{spec['name']}: scale SHA mismatch")
        q = np.load(qpath, mmap_mode="r")
        scales = np.load(spath, mmap_mode="r")
        if q.shape != (spec["n"], rank) or q.dtype != np.int16:
            raise RuntimeError(f"{spec['name']}: int16 factor shape/dtype mismatch")
        if scales.shape != (spec["n"],) or scales.dtype != np.float32:
            raise RuntimeError(f"{spec['name']}: scale shape/dtype mismatch")
        max_error = validate_quantized_rows(q, scales, memory_guard=memory_guard)
        factor_sha = pair_sha256(qpath, spath)
        if factor_sha != meta["factor_sha256"]:
            raise RuntimeError(f"{spec['name']}: composite factor SHA mismatch")
        storage = "row_scaled_int16"
    else:
        raise RuntimeError(f"{spec['name']}: unsupported factor storage")
    return meta


def factor_one(spec, archive: Path, identity: dict, cfg, summary: Path):
    name = spec["name"]
    folder = archive / name
    folder.mkdir(parents=True, exist_ok=True)
    rank = recommended_rank(spec["n"])
    precision = spec["storage"]
    available = int(psutil.virtual_memory().available)
    free_disk = int(shutil.disk_usage(archive).free)
    plan = resource_plan(spec, available, free_disk, cfg)
    print("EVA resource plan", json.dumps(plan, sort_keys=True), flush=True)
    process = psutil.Process(os.getpid())
    memory_stats = {"peak_rss": 0, "minimum_available": available}

    def memory_guard():
        return check_process_memory(process, cfg, memory_stats)

    meta_path = folder / "factor.json"
    if meta_path.is_file():
        meta = verify_factor(folder, spec, identity, memory_guard=memory_guard)
        copy_small_file(meta_path, summary / name / "factor.json")
        copy_small_file(folder / "graph.json", summary / name / "graph.json")
        copy_small_file(folder / "eva-sweeps.jsonl", summary / name / "eva-sweeps.jsonl")
        print(f"{name}: verified completed {precision} factor; skipping", flush=True)
        return {
            "graph": name, "rank": rank, "storage": precision, "status": "verified_existing",
            "factor_sha256": meta["factor_sha256"], "objective": meta["eva"]["objective"],
            "sweeps": meta["eva"]["sweeps"], "elapsed_seconds": meta["eva"]["elapsed_seconds"],
        }
    if available < int(cfg["memory"]["min_available_ram_bytes"]):
        raise MemoryError(f"{name}: protected minimum available RAM is not met")
    if not plan["ram_ok"]:
        raise MemoryError(
            f"{name}: {precision} at recommended rank {rank} exceeds the live RAM budget; "
            "no rank reduction or silent precision change is permitted."
        )
    completed_names = {
        s["name"] for s in cfg["graphs"]
        if (archive / s["name"] / "factor.json").is_file()
    }
    disk_need = required_disk_bytes(cfg["graphs"], spec, cfg, completed_names, archive)
    if disk_need > free_disk:
        raise OSError(
            f"{name}: remaining disk plan requires {disk_need/1e9:.2f} GB; "
            f"only {free_disk/1e9:.2f} GB is free."
        )

    adjacency, graph_meta = prepare_graph(spec, folder, archive)
    expected_solver = {
        "source_identity": identity,
        "graph_csr_sha256": graph_meta["csr_file_sha256"],
        "rank": rank,
        "storage": precision,
        "seed": int(cfg["eva"]["seed"]),
        "tolerance": float(cfg["eva"]["tolerance"]),
    }
    memory_guard()
    samples = 0
    log_path = folder / "eva-sweeps.jsonl"

    def on_sweep(state):
        nonlocal samples
        rss, avail = memory_guard()
        samples += 1
        record = {
            **state,
            "process_rss_bytes": rss,
            "system_available_ram_bytes": avail,
            "sample_unix": time.time(),
            "storage": precision,
            "rank": rank,
            "memory_mode": "npy_memmap_with_blockwise_access",
        }
        with log_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, sort_keys=True) + "\n")
        if int(state["sweeps"]) % int(cfg["eva"]["checkpoint_every"]) == 0:
            print(
                f"{name}: rank={rank} storage={precision} sweep={state['sweeps']} "
                f"objective={state['objective']:.8f} elapsed={state['elapsed_seconds']:.1f}s "
                f"RSS={rss/1e9:.2f}GB available={avail/1e9:.2f}GB",
                flush=True,
            )
            e42.check_space(folder)

    prior_checkpoint_source = None
    old_checkpoint = folder / "eva-q16-state.json"
    if old_checkpoint.is_file():
        prior_checkpoint_source = read_json(old_checkpoint).get("identity", {}).get("experiment_source_identity")
    with threadpool_limits(limits=1):
        if precision == "float64":
            eva64.vector_objective = e42.chunked_objective
            checkpoint = folder / "eva.npz"
            base_identity = eva64._identity
            def e047_float64_identity(a, p, seed, tolerance):
                value = base_identity(a, p, seed, tolerance)
                value["experiment_source_identity"] = identity
                value["algorithm"] = "eva-sequential-numba-e047-float64-v1"
                return value
            eva64._identity = e047_float64_identity
            try:
                vectors, state = eva64.solve_eva_numba(
                    adjacency,
                    rank=rank,
                    tolerance=float(cfg["eva"]["tolerance"]),
                    max_sweeps=int(cfg["eva"]["max_sweeps"]),
                    seed=int(cfg["eva"]["seed"]),
                    checkpoint_path=checkpoint,
                    checkpoint_every=int(cfg["eva"]["checkpoint_every"]),
                    on_sweep=on_sweep,
                    time_target_seconds=float(cfg["eva"]["time_target_seconds"]),
                )
            finally:
                eva64._identity = base_identity
            exact = float(e42.chunked_objective(adjacency, vectors))
            if not np.isclose(exact, float(state["objective"]), rtol=1e-8, atol=1e-5):
                raise ArithmeticError(f"{name}: float64 objective audit failed")
            if vectors.shape != (spec["n"], rank):
                raise AssertionError(f"{name}: wrong float64 factor shape")
            factor_path = folder / "factor.npy"
            save_npy_atomic(factor_path, vectors)
            factor_file_sha = sha256_file(factor_path)
            factor_sha = factor_file_sha
            factor_files = {"vectors": factor_path.name, "scales": None}
            unit_error = 0.0
            for lo in range(0, len(vectors), 8192):
                unit_error = max(
                    unit_error,
                    float(np.max(np.abs(np.linalg.norm(vectors[lo:lo+8192], axis=1)-1.0))),
                )
        else:
            checkpoint = folder / "eva-q16-state.json"
            q, scales, state = solve_eva_int16(
                adjacency,
                rank=rank,
                tolerance=float(cfg["eva"]["tolerance"]),
                max_sweeps=int(cfg["eva"]["max_sweeps"]),
                seed=int(cfg["eva"]["seed"]),
                checkpoint_path=checkpoint,
                checkpoint_every=int(cfg["eva"]["checkpoint_every"]),
                on_sweep=on_sweep,
                time_target_seconds=float(cfg["eva"]["time_target_seconds"]),
                block_rows=int(cfg["eva"]["block_rows"]),
                sweep_block_rows=int(cfg["eva"]["sweep_block_rows"]),
                source_identity=identity,
                memory_guard=memory_guard,
            )
            sweep_kernel, objective_kernel = _compiled_int16_kernels()
            kernel_value = chunked_quantized_objective(
                objective_kernel, adjacency, q, scales,
                int(cfg["eva"]["sweep_block_rows"]), memory_guard,
            )
            exact = independent_quantized_objective(
                adjacency, q, scales, memory_guard=memory_guard
            )
            if not np.isclose(kernel_value, exact, rtol=1e-8, atol=2e-5):
                raise ArithmeticError(f"{name}: independent int16 objective implementations disagree")
            if not np.isclose(exact, float(state["objective"]), rtol=1e-8, atol=2e-5):
                raise ArithmeticError(f"{name}: int16 objective audit failed")
            unit_error = validate_quantized_rows(q, scales, memory_guard=memory_guard)
            qpath = folder / "factor_q16.npy"
            spath = folder / "factor_scale.npy"
            flush_memmap(qpath, q)
            flush_memmap(spath, scales)
            factor_file_sha = {
                "vectors": sha256_file(qpath),
                "scales": sha256_file(spath),
            }
            factor_sha = pair_sha256(qpath, spath)
            factor_files = {"vectors": qpath.name, "scales": spath.name}

    state_clean = {k: v for k, v in state.items() if k not in ("rng_state", "in_progress")}
    factor_meta = {
        "identity": identity,
        "graph": graph_meta,
        "rank": rank,
        "rank_rule": cfg["rank_rule"],
        "storage": precision,
        "factor_files": factor_files,
        "factor_file_sha256": factor_file_sha,
        "factor_file_sha256s": factor_file_sha if isinstance(factor_file_sha, dict) else None,
        "factor_sha256": factor_sha,
        "eva": state_clean,
        "exact_objective_audit": exact,
        "max_unit_norm_error": unit_error,
        "estimated_required_ram_bytes": plan["estimated_ram_bytes"],
        "factor_storage_bytes": factor_bytes(spec, precision),
        "memory_mode": "npy_memmap_with_blockwise_access",
        "process_rss_limit_bytes": int(cfg["memory"]["max_process_rss_bytes"]),
        "mapped_factor_working_set_budget_bytes": int(cfg["memory"]["mapped_factor_working_set_bytes"]),
        "peak_process_rss_bytes": max(memory_stats["peak_rss"], int(process.memory_info().rss)),
        "minimum_available_ram_bytes": min(memory_stats["minimum_available"], int(psutil.virtual_memory().available)),
        "memory_samples": samples,
        "stop_reason": (
            "converged" if state["converged"]
            else "time_target" if float(state["elapsed_seconds"]) >= float(cfg["eva"]["time_target_seconds"])
            else "sweep_limit"
        ),
        "solver_identity": expected_solver,
        "prior_checkpoint_source_identity": prior_checkpoint_source,
    }
    write_json(meta_path, factor_meta)
    # Release the in-memory factor before the independent memory-mapped audit.
    if precision == "float64":
        del vectors
    else:
        del q, scales
    gc.collect()
    # Re-open through memory maps and independently re-check provenance and norms.
    verify_factor(folder, spec, identity, memory_guard=memory_guard)
    for source, target in (
        (meta_path, summary / name / "factor.json"),
        (folder / "graph.json", summary / name / "graph.json"),
        (log_path, summary / name / "eva-sweeps.jsonl"),
    ):
        copy_small_file(source, target)
    return {
        "graph": name, "rank": rank, "storage": precision, "status": "computed",
        "factor_sha256": factor_sha, "objective": exact, "sweeps": int(state["sweeps"]),
        "elapsed_seconds": float(state["elapsed_seconds"]),
        "peak_process_rss_bytes": factor_meta["peak_process_rss_bytes"],
        "max_unit_norm_error": unit_error,
    }


def copy_small_file(source: Path, destination: Path):
    if source.is_file():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def wait_for_graph_memory(spec, archive, cfg, timeout=180):
    if (archive / spec["name"] / "factor.json").is_file():
        return  # Existing factors are verified blockwise, not re-solved.
    deadline = time.monotonic() + timeout
    while True:
        available = int(psutil.virtual_memory().available)
        plan = resource_plan(spec, available, shutil.disk_usage(archive).free, cfg)
        if plan["ram_ok"] and available >= cfg["memory"]["min_available_ram_bytes"]:
            return
        if time.monotonic() >= deadline:
            raise MemoryError(f"{spec['name']}: RAM still below unchanged planning budget after recovery polling: {plan}")
        print(f"{spec['name']}: waiting for available RAM after prior graph process exit: {available/1e9:.2f} GB", flush=True)
        time.sleep(5)


def run_one_child(name, archive, summary):
    if os.environ.get("RUNNER_NAME") != EXPECTED_RUNNER or os.environ.get("COMPUTERNAME") != EXPECTED_COMPUTER:
        raise RuntimeError("Wrong runner or physical VM")
    cfg = read_json(CONFIG)
    spec = next(s for s in cfg["graphs"] if s["name"] == name)
    receipt = summary / name / "factor-result.json"
    try:
        configure_process_working_set_limit(int(cfg["memory"]["max_process_rss_bytes"]))
        result = factor_one(spec, archive, source_identity(), cfg, summary)
        write_json(receipt, result)
    except Exception as exc:
        write_json(receipt, {"graph": name, "status": "failed",
                             "exception": type(exc).__name__, "message": str(exc)})
        raise


def run_all(archive: Path, summary: Path):
    if os.environ.get("RUNNER_NAME") != EXPECTED_RUNNER:
        raise RuntimeError(f"Wrong runner name: {os.environ.get('RUNNER_NAME')}")
    if os.environ.get("COMPUTERNAME") != EXPECTED_COMPUTER:
        raise RuntimeError(f"Wrong physical VM: {os.environ.get('COMPUTERNAME')}")
    cfg = read_json(CONFIG)
    archive.mkdir(parents=True, exist_ok=True)
    summary.mkdir(parents=True, exist_ok=True)
    identity = source_identity()
    configure_process_working_set_limit(int(cfg["memory"]["max_process_rss_bytes"]))
    available = int(psutil.virtual_memory().available)
    free_disk = int(shutil.disk_usage(archive).free)
    if available < int(cfg["memory"]["min_available_ram_bytes"]):
        raise MemoryError("Available RAM is below the protected 8 GiB reserve")
    plan = [
        resource_plan(spec, available, free_disk, cfg)
        for spec in cfg["graphs"]
    ]
    disk_need = required_disk_bytes(
        cfg["graphs"],
        max(cfg["graphs"], key=lambda s: factor_bytes(s, s["storage"])),
        cfg,
        archive=archive,
    )
    write_json(summary / "resource-plan.json", {
        "available_ram_bytes": available,
        "free_disk_bytes": free_disk,
        "plans": plan,
        "disk_requirement_bytes": disk_need,
        "excluded_already_solved_graphs": cfg.get("excluded_already_solved_graphs", []),
    })
    for row in plan:
        print("EVA plan", json.dumps(row, sort_keys=True), flush=True)
    # Recheck live RAM in each fresh graph process, rather than rejecting
    # the whole batch based on a transient initial memory snapshot.
    if disk_need > free_disk:
        raise OSError(
            f"Experiment047 needs {disk_need/1e9:.2f} GB free for all ten factors, "
            f"checkpoints and reserve; only {free_disk/1e9:.2f} GB is available."
        )
    ordered = sorted(
        cfg["graphs"],
        key=lambda s: required_ram_bytes(s, s["storage"], cfg),
        reverse=True,
    )
    results, failures = [], []
    write_json(summary / "run-summary.json", {
        "protocol": cfg["protocol"], "runner": EXPECTED_RUNNER,
        "computer": EXPECTED_COMPUTER, "status": "running",
        "results": [], "failures": [],
    })
    for spec in ordered:
        try:
            # A separate process releases all memory maps, native allocations
            # and traceback references even if a graph fails mid-initialization.
            name = spec["name"]
            receipt = summary / name / "factor-result.json"
            receipt.unlink(missing_ok=True)
            wait_for_graph_memory(spec, archive, cfg)
            completed = subprocess.run([
                sys.executable, "-u", str(Path(__file__).resolve()), "factor-one",
                "--graph", name, "--archive", str(archive), "--summary", str(summary),
            ], check=False)
            if completed.returncode != 0:
                if receipt.is_file():
                    error = read_json(receipt)
                    raise RuntimeError(f"{error.get('exception')}: {error.get('message')}")
                raise RuntimeError(f"Graph subprocess exited {completed.returncode} without a receipt")
            result = read_json(receipt)
            if result.get("graph") != name or result.get("status") not in ("computed", "verified_existing"):
                raise RuntimeError(f"{name}: invalid subprocess result receipt")
            results.append(result)
        except Exception as exc:
            failures.append({
                "graph": spec["name"], "exception": type(exc).__name__,
                "message": str(exc),
            })
            print(f"FAILED {spec['name']}: {type(exc).__name__}: {exc}", flush=True)
            folder = archive / spec["name"]
            for filename in ("graph.json", "eva-sweeps.jsonl"):
                copy_small_file(folder / filename, summary / spec["name"] / filename)
            if (folder / "eva-identity.json").exists():
                copy_small_file(folder / "eva-identity.json", summary / spec["name"] / "eva-identity.json")
        finally:
            gc.collect()
        write_json(summary / "run-summary.json", {
            "protocol": cfg["protocol"], "runner": EXPECTED_RUNNER,
            "computer": EXPECTED_COMPUTER,
            "status": "partial" if failures else "running",
            "results": results, "failures": failures,
        })
    final = {
        "protocol": cfg["protocol"], "runner": EXPECTED_RUNNER,
        "computer": EXPECTED_COMPUTER,
        "status": "complete" if not failures and len(results) == len(cfg["graphs"]) else "partial",
        "results": results, "failures": failures,
        "archive_root": str(archive), "completed_unix": time.time(),
    }
    write_json(summary / "run-summary.json", final)
    print(json.dumps(final, indent=2), flush=True)
    if failures or len(results) != len(cfg["graphs"]):
        raise RuntimeError("Experiment047 factor stage is incomplete")
    return final


def test():
    cfg = read_json(CONFIG)
    memory = cfg["memory"]
    trim_target = int(memory["rss_trim_target_bytes"])
    hard_limit = int(memory["max_process_rss_bytes"])
    assert 0 < trim_target < hard_limit
    working_set = configure_process_working_set_limit(hard_limit)
    # Regression: explicitly execute the previously untested trim path.
    trim_process_working_set()
    current_identity = source_identity()
    legacy = LEGACY_SOURCE.read_bytes().replace(b"\r\n", b"\n")
    for data in (legacy, legacy.replace(b"\n", b"\r\n")):
        prior = {**current_identity, "sources": {
            **current_identity["sources"], EVA_SOURCE_KEY: hashlib.sha256(data).hexdigest()
        }}
        assert compatible_source_identity(prior, current_identity)
        assert not compatible_source_identity({**prior, "numpy": "wrong"}, current_identity)
        bad = {**prior, "sources": {**prior["sources"], EVA_SOURCE_KEY: "0"*64}}
        assert not compatible_source_identity(bad, current_identity)
    if os.name == "nt":
        assert working_set is not None
        assert working_set["maximum_bytes"] == hard_limit
        assert working_set["minimum_bytes"] > 0
        assert working_set["flags"] & 0x00000004
        print(
            "PASS Windows hard working-set limit: "
            f"minimum={working_set['minimum_bytes']} "
            f"maximum={working_set['maximum_bytes']} "
            f"flags=0x{working_set['flags']:08x}",
            flush=True,
        )
    specs = cfg["graphs"]
    expected = {
        "adaptive": (3693, "row_scaled_int16"),
        "AS365": (2757, "row_scaled_int16"),
        "great-britain": (3933, "row_scaled_int16"),
        "hugetrace-00000": (3030, "row_scaled_int16"),
        "hugetric-00000": (3414, "row_scaled_int16"),
        "hugetric-00010": (3632, "row_scaled_int16"),
        "liveJournal": (2828, "row_scaled_int16"),
        "M6": (2647, "row_scaled_int16"),
        "NLR": (2886, "row_scaled_int16"),
        "rgg_n_2_22": (2897, "row_scaled_int16"),
    }
    excluded = set(cfg["excluded_already_solved_graphs"])
    assert excluded == {"amazon", "dblp", "delaunay_n21", "rgg_n_2_21", "youtube"}
    assert {spec["name"] for spec in specs} == set(expected)
    assert not ({spec["name"] for spec in specs} & excluded)
    assert len(specs) == 10
    for spec in specs:
        assert (recommended_rank(spec["n"]), spec["storage"]) == expected[spec["name"]]
    # Full recommended ranks are feasible under the 40 GB RSS cap because
    # the int16 factor is file-backed and accessed in bounded blocks.
    available = 47_000_000_000
    for spec in specs:
        plan = resource_plan(spec, available, 700_000_000_000, cfg)
        assert plan["ram_ok"], plan
        assert plan["rank"] == expected[spec["name"]][0]
        assert plan["factor_bytes"] > 0
        assert plan["memory_mode"] == "npy_memmap_with_blockwise_access"
        assert plan["estimated_ram_bytes"] <= plan["ram_budget_bytes"]
    disk_need = required_disk_bytes(
        specs, max(specs, key=lambda s: factor_bytes(s, s["storage"])), cfg
    )
    assert disk_need < 700_000_000_000, disk_need

    # Validate exact row-scaled encoding, objective identity and monotonic
    # coordinate ascent on a small signed graph.
    from scipy import sparse
    rng = np.random.default_rng(46)
    raw = np.array([
        [0., 1., -2., 0., 1., 0.],
        [1., 0., 1., -1., 0., 1.],
        [-2., 1., 0., 1., 0., 0.],
        [0., -1., 1., 0., 1., 0.],
        [1., 0., 0., 1., 0., -1.],
        [0., 1., 0., 0., -1., 0.],
    ])
    a = sparse.csr_matrix(raw)
    import tempfile
    with tempfile.TemporaryDirectory() as temporary:
        checkpoint = Path(temporary) / "eva-q16-state.json"
        solve_eva_int16(
            a, rank=4, seed=46, max_sweeps=2, checkpoint_every=1,
            checkpoint_path=checkpoint, time_target_seconds=1000, block_rows=2,
        )
        q, scales, state = solve_eva_int16(
            a, rank=4, seed=46, max_sweeps=3, checkpoint_every=1,
            checkpoint_path=checkpoint, time_target_seconds=1000, block_rows=2,
        )
        assert state["sweeps"] == 3, state
        q_test = np.asarray(q).copy()
        scales_test = np.asarray(scales).copy()
        del q, scales
    q, scales = q_test, scales_test
    validate_quantized_rows(q, scales)
    _, objective_kernel = _compiled_int16_kernels()
    exact = chunked_quantized_objective(objective_kernel, a, q, scales, 2)
    decoded = q.astype(np.float64) * scales.astype(np.float64)[:, None]
    reference = float(eva64.vector_objective(a, decoded))
    independent = independent_quantized_objective(a, q, scales)
    assert np.isclose(exact, reference, atol=1e-10, rtol=1e-10)
    assert np.isclose(exact, independent, atol=1e-10, rtol=1e-10)
    assert exact >= float(state["objective"]) - 2e-5
    z = rng.standard_normal(4)
    assert np.array_equal(q @ z > 0, decoded @ z > 0)
    assert np.max(np.abs(np.linalg.norm(decoded, axis=1) - 1.0)) < 2e-6
    e42.test_mat_loaders()
    assert int(cfg["memory"]["max_process_rss_bytes"]) == 40_000_000_000
    assert int(cfg["memory"]["rss_trim_target_bytes"]) < int(cfg["memory"]["max_process_rss_bytes"])
    assert int(cfg["memory"]["mapped_factor_working_set_bytes"]) < int(cfg["memory"]["max_process_rss_bytes"])
    print("PASS E047 full recommended ranks, 40 GB memmap resource plan, int16 EVA, checkpoint resume, MATLAB loaders and objective audits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("test", "factor", "factor-one"))
    parser.add_argument("--graph")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    if args.stage == "test":
        test()
    else:
        if args.archive is None or args.summary is None:
            parser.error("factor requires --archive and --summary")
        if args.stage == "factor-one":
            if not args.graph:
                parser.error("factor-one requires --graph")
            run_one_child(args.graph, args.archive, args.summary)
        else:
            run_all(args.archive, args.summary)
