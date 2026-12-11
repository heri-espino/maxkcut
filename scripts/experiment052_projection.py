"""Experiment048 rounding trace for float64 and row-scaled int16 EVA factors."""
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


