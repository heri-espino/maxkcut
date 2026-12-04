# Experiment045 — memory-calibrated common-rank EVA factors

**Status:** prospective; numerical execution has not been verified. This experiment is isolated from Experiment044 and uses the separate runner `action-runner-maxkut`.

## Objective

Compute one additional EVA factor for each of the five graphs in Experiment044 (Amazon, DBLP, Delaunay n21, RGG n2 21, YouTube). Use one common embedding dimension across all five graphs so subsequent rounding comparisons remain rank-matched. This is a factor-generation experiment only; no rounding trajectories are run here.

The rank is not fixed arbitrarily at 1000. It is selected once as the largest common integer rank that satisfies the measured RAM and disk constraints for every graph. The selected rank is frozen in the runner archive and cannot be silently reduced on resume.

## Rank and memory rule

For a graph with (n) vertices and rank (p), the float64 factor requires

[
B_{mathrm{factor}}(n,p)=8np 	ext{bytes}.
]

The conservative working-memory estimate reuses the E042 resource model:

[
M_{mathrm{est}}(n,m,p)
=leftlfloor1.15(8np)ightfloor
+256n+160m+2cdot2^{30}.
]

At preflight, let (A) be currently available physical memory. The estimated RAM budget is

[
M_{mathrm{budget}}=min(40{,}000{,}000{,}000, 0.8A).
]

For all five graphs, the disk estimate reserves one final factor checkpoint per graph, one additional temporary checkpoint for atomic replacement, and 20 GiB for graph inputs and operational headroom:

[
D_{mathrm{est}}(p)
=sum_{i=1}^{5}8n_ip
+max_i(8n_ip)
+20cdot2^{30}.
]

The selected rank is

[
p^star=maxleft{pinmathbb{N}:
M_{mathrm{est}}(n_i,m_i,p)le M_{mathrm{budget}} orall i,quad
D_{mathrm{est}}(p)le D_{mathrm{free}}
ight}.
]

The code uses integer binary search and records the exact byte counts. With 47,000,000,000 bytes available and sufficient disk, the RAM constraint gives **p = 1,689**; the RGG n2 21 graph is the limiting instance. If the machine reports a different available-memory value or insufficient free disk, the selected rank may differ. The exact rank is written to `rank-selection.json` before factorization and is immutable for that archive.

The process has a hard 40 GB RSS ceiling and stops at a protected 8 GiB minimum system-available-memory threshold. The sweep callback records process RSS and system-available RAM. The resource estimator is a conservative planning model, not a substitute for this live guard.

## Numerical protocol

- Solver: existing E042 sequential Numba EVA implementation; no solver algorithm changes.
- One process, one numerical thread; graphs are factored sequentially, largest estimated-memory graph first.
- Float64; seed 2026; angular tolerance (10^{-3}); maximum 10,000 sweeps.
- Soft elapsed-time target: 1,200 seconds, checked at checkpoint boundaries; a single sweep/checkpoint may overrun it.
- Atomic EVA checkpoints every five sweeps, including the RNG state.
- Final objective is independently recomputed using the chunked sparse objective; factor shape, finiteness, and unit row norms are checked.
- Existing E041 graph inputs may be reused only after SHA verification; otherwise the sparse SuiteSparse MATLAB source is downloaded and converted without densifying.
- MATLAB v5 and v7.3 sparse loaders are covered by synthetic tests.
- No automatic rank reduction, float32 fallback, alternate solver, or dependency upgrade is allowed.

## Runner isolation

The numerical job requires the custom GitHub runner label `eva-memory-64gb` and checks the exact runner name `action-runner-maxkut` before checkout and computation. The standard labels alone are insufficient because PCAG103A-13 and action-runner-maxkut both advertise Windows/X64. The custom label prevents the job from being assigned to PCAG103A-13; the name guard is a second fail-closed check.

The workflow requires the existing `maxkcut` Conda environment and verifies NumPy, SciPy, Numba, threadpoolctl, psutil, and h5py. It does not create or modify the environment. If the environment or dependencies are unavailable, the job stops before numerical work.

Experiment044 remains assigned to PCAG103A-13. Experiment045 uses a separate concurrency group and a separate persistent archive:

`%USERPROFILE%\maxkcut-archives\experiment045\snap-memory-calibrated-eva-v1`.

## Outputs and reproducibility

The full compressed `eva.npz` factors, graph inputs, and sweep logs remain in the persistent archive on action-runner-maxkut. Only compact manifests, graph hashes, EVA diagnostics, and sweep telemetry are committed under:

`results/snap/experiment045-memory-calibrated-eva/run-<RUN_ID>/`.

The factor SHA-256, source identity, software versions, runner identity, rank-selection record, graph CSR hash, sweep count, objective, convergence state, elapsed time, peak RSS, and minimum available RAM are recorded. No large factor arrays are uploaded as GitHub artifacts or committed to Git.

Reproduce the hosted checks with:

```bash
python scripts/experiment045_eva.py test
python -m py_compile scripts/experiment045_eva.py scripts/experiment042_snap.py scripts/experiment042_eva.py
```

The self-hosted workflow performs the hardware/Conda preflight and sequential factorization. Reruns reuse only byte-verified completed factors and compatible atomic checkpoints. A changed code/environment identity or changed frozen rank fails closed.

## Interpretation and limits

A memory-maximized common rank is a resource-constrained experimental choice, not a theorem that the resulting factor is optimal or that a larger rank necessarily improves the discrete cut. EVA is a nonconvex factorized optimization; the resulting objective is a primal feasible value, not a certified SDP upper bound. No Max-Cut quality claims are made until the factors are used in a separately specified rounding comparison.

The rank-selection formula is calibrated from the E042 conservative estimate and live memory telemetry. Actual peak memory, sweep time, and convergence must be reported; no performance result is assumed in advance.
