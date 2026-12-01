"""Prepared-graph variant of the frozen exact sweep; identical arithmetic and checks.
Only invariant graph preparation is hoisted. The historical shared module is untouched.
"""
import numpy as np
from scipy import sparse
from maxkcut.eva_direct_rounding import _unit, _sweep_kernel
from maxkcut.io import edge_arrays
from maxkcut.objective import cut_weight

def prepare(graph):
    # Preserve the edge-array order of the historical function.
    edges=edge_arrays(graph)
    csr=sparse.csr_matrix(graph,copy=True)
    csr.sort_indices()
    return csr,edges

def optimize_prepared(prepared, vectors, normal, tangent):
    """Exact signed-Max-Cut line sweep for a specified great semicircle.

    Floating-point near-degenerate angles may not permit reliable
    reconstruction of a predicted interval. In that exceptional case
    return the original direction without claiming a better realized cut.
    """
    csr,graph_edges=prepared
    y = np.asarray(vectors, dtype=np.float64)
    r = _unit(normal)
    if r is None or y.ndim != 2 or y.shape[1] != r.size:
        raise ValueError("Invalid EVA matrix or rounding normal")
    if csr.shape != (y.shape[0], y.shape[0]):
        raise ValueError("Graph and EVA factor vertex counts disagree")
    v = np.asarray(tangent, dtype=np.float64)
    v = _unit(v - float(v@r)*r)
    if v is None:
        raise ValueError("Tangent direction must be independent of normal")
    a, b = y@r, y@v
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Non-finite projected EVA factor")
    baseline_labels = (a > 0).astype(np.int8)
    baseline = float(cut_weight(graph_edges, baseline_labels))

    # At theta -> -pi/2, the sign of -b determines the first cut.
    # Rows with exactly b=0 keep the sign of a throughout the open arc.
    first_labels = np.zeros(len(a), dtype=np.int8)
    first_labels[b < 0] = 1
    fixed = b == 0.
    first_labels[fixed] = (a[fixed] > 0).astype(np.int8)
    active = np.flatnonzero(~fixed)
    angles = np.arctan(-a[active]/b[active])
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

    # Pick an interior angle in the best event-free interval.
    lo = float(event_angles[prefix-1]) if prefix else -np.pi/2
    hi = float(event_angles[prefix]) if prefix < len(event_angles) else np.pi/2
    theta = float(0.5 * lo + 0.5 * hi)
    candidate = _unit(np.cos(theta)*r + np.sin(theta)*v)
    if candidate is None:
        raise RuntimeError("Line sweep produced invalid rounded direction")
    actual_labels = (y@candidate > 0).astype(np.int8)
    final_cut = float(cut_weight(graph_edges, actual_labels))
    numerically_valid = bool(
        np.array_equal(actual_labels, expected_partition)
        and np.isclose(final_cut, predicted, atol=1e-6, rtol=0)
    )
    if not numerically_valid:
        # E.g. projections near machine-zero causing a direction/cut
        # mismatch. Never claim the unattainable sweep score.
        candidate = r.copy()
        actual_labels = baseline_labels.copy()
        final_cut = baseline
    if final_cut + 1e-8 < baseline:
        # The current r is a legal angle=0 point on the SAME arc.
        # Using it as a fallback makes exact realized cut monotone.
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


