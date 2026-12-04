"""Experiment047 rounding trace for float64 and row-scaled int16 EVA factors."""
from __future__ import annotations

import json
import time
from array import array
from pathlib import Path

import numpy as np

import experiment033_raw_hyperplane_sweep as e33
import experiment036_inertia_guided as e36
import experiment038_patience300 as e38
from maxkcut.eva_direct_rounding import _unit, _sweep_kernel
from maxkcut.objective import cut_weight


def project_rows(vectors, directions, scales=None, block_rows=1024, memory_guard=None):
    """Project a memory-mapped factor in bounded blocks; never cast the full factor."""
    directions = np.asarray(directions, dtype=np.float64)
    one_direction = directions.ndim == 1
    if one_direction:
        directions = directions[:, None]
    if directions.ndim != 2 or directions.shape[0] != vectors.shape[1]:
        raise ValueError("Projection direction has an incompatible shape")
    output = np.empty((vectors.shape[0], directions.shape[1]), dtype=np.float64)
    for lo in range(0, vectors.shape[0], block_rows):
        hi = min(lo + block_rows, vectors.shape[0])
        block = np.asarray(vectors[lo:hi], dtype=np.float64)
        if scales is not None:
            block *= scales[lo:hi].astype(np.float64)[:, None]
        output[lo:hi] = block @ directions
        if memory_guard is not None:
            memory_guard()
    return output[:, 0] if one_direction else output


def sums(vectors, labels, scales=None, block_rows=1024):
    """Float64 group sums; decode row-scaled int16 only in bounded row blocks."""
    out = np.zeros((2, vectors.shape[1]), dtype=np.float64)
    for lo in range(0, len(labels), block_rows):
        hi = min(lo + block_rows, len(labels))
        block = vectors[lo:hi]
        local = labels[lo:hi]
        for group in (0, 1):
            rows = np.flatnonzero(local == group)
            if not len(rows):
                continue
            values = np.asarray(block[rows], dtype=np.float64)
            if scales is not None:
                values *= scales[lo + rows].astype(np.float64)[:, None]
            out[group] += values.sum(axis=0)
    return out


def row_vector(vectors, index, scales=None):
    value = np.asarray(vectors[index], dtype=np.float64)
    if scales is not None:
        value *= float(scales[index])
    return value


def centers_blocked(vectors, labels, rng, scales=None):
    raw = sums(vectors, labels, scales)
    out = []
    for group in (0, 1):
        norm = np.linalg.norm(raw[group])
        if norm > 1e-12:
            out.append(raw[group] / norm)
        else:
            out.append(row_vector(vectors, int(rng.integers(len(vectors))), scales))
    return np.asarray(out)


def optimize_prepared_factor(prepared, vectors, normal, tangent, memory_guard=None):
    """Exact semicircle sweep without expanding a quantized factor.

    For row-scaled int16, y_i = s_i q_i with s_i > 0. Both projections
    (y_i.r, y_i.v) share the same positive scale, so their signs and event
    angle atan(-a_i/b_i) are exactly those obtained from q_i. No n-by-p
    float64 reconstruction is needed.
    """
    csr, graph_edges = prepared
    y = vectors
    r = _unit(normal)
    if r is None or y.ndim != 2 or y.shape[1] != r.size:
        raise ValueError("Invalid EVA matrix or rounding normal")
    if csr.shape != (y.shape[0], y.shape[0]):
        raise ValueError("Graph and EVA factor vertex counts disagree")
    v = np.asarray(tangent, dtype=np.float64)
    v = _unit(v - float(v @ r) * r)
    if v is None:
        raise ValueError("Tangent direction must be independent of normal")
    a = project_rows(y, r, memory_guard=memory_guard)
    b = project_rows(y, v, memory_guard=memory_guard)
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Non-finite projected EVA factor")
    baseline_labels = (a > 0).astype(np.int8)
    baseline = float(cut_weight(graph_edges, baseline_labels))
    first_labels = np.zeros(len(a), dtype=np.int8)
    first_labels[b < 0] = 1
    fixed = b == 0.0
    first_labels[fixed] = (a[fixed] > 0).astype(np.int8)
    active = np.flatnonzero(~fixed)
    angles = np.arctan(-a[active] / b[active])
    ordering = np.argsort(angles, kind="stable")
    ordered_vertices = active[ordering].astype(np.int32)
    event_angles = np.asarray(angles[ordering], dtype=np.float64)
    initial_cut = float(cut_weight(graph_edges, first_labels))
    prefix, predicted = _sweep_kernel()(
        csr.indptr, csr.indices, csr.data,
        first_labels, ordered_vertices, event_angles, initial_cut,
    )
    expected_partition = first_labels.copy()
    expected_partition[ordered_vertices[:prefix]] ^= 1
    audited = float(cut_weight(graph_edges, expected_partition))
    if not np.isclose(audited, predicted, atol=1e-6, rtol=0):
        raise RuntimeError("Exact signed sweep gain increments are inconsistent")
    lo = float(event_angles[prefix - 1]) if prefix else -np.pi / 2
    hi = float(event_angles[prefix]) if prefix < len(event_angles) else np.pi / 2
    theta = float(0.5 * lo + 0.5 * hi)
    candidate = _unit(np.cos(theta) * r + np.sin(theta) * v)
    if candidate is None:
        raise RuntimeError("Line sweep produced invalid rounded direction")
    actual_labels = (project_rows(y, candidate, memory_guard=memory_guard) > 0).astype(np.int8)
    final_cut = float(cut_weight(graph_edges, actual_labels))
    numerically_valid = bool(
        np.array_equal(actual_labels, expected_partition)
        and np.isclose(final_cut, predicted, atol=1e-6, rtol=0)
    )
    if not numerically_valid or final_cut + 1e-8 < baseline:
        candidate = r.copy()
        actual_labels = baseline_labels.copy()
        final_cut = baseline
    return candidate, actual_labels, {
        "initial_cut": baseline,
        "predicted_arc_max": float(predicted),
        "realized_arc_cut": final_cut,
        "improvement": final_cut - baseline,
        "events": len(active),
        "distinct_events": int(np.unique(event_angles).size),
        "numerically_valid": numerically_valid,
        "theta": theta,
        "selected_prefix": int(prefix),
    }


def trace(
    graph, vectors, scales, r, x, c, km_rng, rng, method_index, prepared,
    certified=None, budget_ns=100_000_000_000, test_steps=None, memory_guard=None,
    min_steps=1000, patience=100, progress=None, key=None,
):
    """E044 stopping/checkpoint protocol, generalized to compact factors."""
    edges = prepared[1]
    r = r.copy()
    x = x.copy()
    previous = x.copy()
    best = float(c)
    failed = True
    cuts = array("d", [c])
    wall = array("q", [0])
    cpu = array("q", [0])
    intervals = array("q", [1])
    record_idx = [0]
    record_labels = [np.packbits(x)]
    prior_wall = prior_cpu = 0

    if progress is not None and progress.is_file():
        with np.load(progress, allow_pickle=False) as z:
            state = json.loads(str(z["state"].item()))
            if state["key"] != key or float(z["cut"][0]) != c:
                raise ValueError("Rounding progress identity mismatch")
            r = z["r"].copy()
            x = z["x"].copy()
            previous = z["previous"].copy()
            cuts = array("d", z["cut"])
            wall = array("q", z["wall_ns"])
            cpu = array("q", z["cpu_ns"])
            intervals = array("q", z["intervals"])
            record_idx = z["record_idx"].tolist()
            record_labels = list(z["record_labels"])
            best = float(state["best"])
            failed = bool(state["failed"])
            km_rng.bit_generator.state = state["km_rng"]
            rng.bit_generator.state = state["rng"]
        prior_wall = wall[-1]
        prior_cpu = cpu[-1]
        if not (len(cuts) == len(wall) == len(cpu) == len(intervals) and best == max(cuts)):
            raise ValueError("Corrupt rounding progress prefix")

    if certified is not None:
        assert c <= certified + 1e-7
    if certified is not None and c >= certified - 1e-8:
        reason = "certified_optimum"
        actual_wall = actual_cpu = 0
    else:
        w0 = time.perf_counter_ns()
        p0 = time.process_time_ns()
        reason = "joint_horizon"
        last_saved = len(cuts) - 1
        last_checkpoint = prior_wall
        while True:
            stable = False
            if method_index != 2:
                z = rng.standard_normal(vectors.shape[1])
            if method_index == 0:
                rr = e33.unit(z)
                xx = (project_rows(vectors, rr, memory_guard=memory_guard) > 0).astype(np.uint8)
                value = e33.score(edges, xx)
                interval_count = 1
            elif method_index in (1, 3):
                if method_index == 3:
                    direction = None
                    if not failed:
                        totals = sums(vectors, x, scales)
                        direction = e36.direction(totals[1], totals[0], "centroid")
                    tangent, _ = e36.tangent(r, direction, z)
                else:
                    tangent = z - (z @ r) * r
                    if np.linalg.norm(tangent) <= 1e-13:
                        tangent = np.eye(len(r))[np.argmin(np.abs(r))]
                        tangent -= (tangent @ r) * r
                    tangent = e33.unit(tangent)
                rr, xx, info = optimize_prepared_factor(prepared, vectors, r, tangent, memory_guard=memory_guard)
                xx = xx.astype(np.uint8)
                value = e33.score(edges, xx)
                interval_count = info["distinct_events"] + 1
                if abs(value - info["realized_arc_cut"]) > 1e-7 or value < best - 1e-7:
                    raise ArithmeticError("Quantized-aware sweep score/monotonicity audit failed")
                hit = value > best + e38.EPS
                if hit:
                    r, x = rr.copy(), xx.copy()
                failed = not hit
            else:
                centers = centers_blocked(vectors, previous, km_rng, scales)
                xx = np.argmax(project_rows(vectors, centers.T, memory_guard=memory_guard), axis=1).astype(np.uint8)
                value = e33.score(edges, xx)
                interval_count = 1
                stable = np.array_equal(xx, previous)
                if not stable:
                    previous = xx.copy()

            if value > best + e38.EPS:
                best = value
                record_idx.append(len(cuts))
                record_labels.append(np.packbits(xx))
            cuts.append(value)
            intervals.append(interval_count)
            cpu_now = prior_cpu + time.process_time_ns() - p0
            wall_now = prior_wall + time.perf_counter_ns() - w0
            cpu.append(cpu_now)
            wall.append(wall_now)

            if certified is not None:
                assert best <= certified + 1e-7
            if certified is not None and best >= certified - 1e-8:
                reason = "certified_optimum"
                break
            if stable:
                reason = "stable"
                break
            if len(cuts) - 1 >= min_steps and wall_now >= budget_ns:
                reason = "joint_horizon"
                break
            if method_index != 2 and len(cuts) - 1 - record_idx[-1] >= patience:
                reason = "stagnation"
                break

            test_stop = test_steps is not None and len(cuts) - 1 >= test_steps
            if progress is not None and (
                test_stop
                or len(cuts) - 1 - last_saved >= 25
                or wall_now - last_checkpoint >= 60_000_000_000
            ):
                e38.write_npz(progress, dict(
                    cut=np.asarray(cuts), wall_ns=np.asarray(wall),
                    cpu_ns=np.asarray(cpu), intervals=np.asarray(intervals),
                    record_idx=np.asarray(record_idx),
                    record_labels=np.asarray(record_labels, dtype=np.uint8),
                    r=r, x=x, previous=previous,
                    state=np.asarray(json.dumps(dict(
                        key=key, best=best, failed=bool(failed),
                        km_rng=km_rng.bit_generator.state,
                        rng=rng.bit_generator.state,
                    ), sort_keys=True)),
                ))
                prior_cpu = cpu_now
                prior_wall = wall_now
                p0 = time.process_time_ns()
                w0 = time.perf_counter_ns()
                last_saved = len(cuts) - 1
                last_checkpoint = wall_now
            if test_stop:
                reason = "test_steps"
                break
        actual_cpu = prior_cpu + time.process_time_ns() - p0
        actual_wall = prior_wall + time.perf_counter_ns() - w0

    return dict(
        cut=np.asarray(cuts),
        wall_ns=np.asarray(wall),
        cpu_ns=np.asarray(cpu),
        intervals=np.asarray(intervals),
        record_idx=np.asarray(record_idx, dtype=np.int64),
        record_labels=np.asarray(record_labels, dtype=np.uint8),
        actual_wall_ns=np.int64(actual_wall),
        actual_cpu_ns=np.int64(actual_cpu),
        reason=np.asarray(reason),
    )
