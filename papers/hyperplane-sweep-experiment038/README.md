# Hyperplane sweep technical contribution (Experiment038)

Short, editable LaTeX draft for integration into the collaborative manuscript. The abstract, introduction, author order and broader discussion are intentionally left to the collaborators. This is distinct from the historical `papers/hyperplane-sweep` Experiment025 manuscript, which remains unchanged.

## Files and build

- `main.tex`: standalone wrapper; use `technical.tex` directly in the larger manuscript.
- `technical.tex`: SDP-rank rationale, geometric intuition, exact open-interval sweep, gain derivation, pseudocode, single-direction complexity, PHS-B parallel algorithm and work/span analysis, tangent policies, prior-art distinctions, matched E038 benchmark and limitations.
- `results-table.tex`: extracted from committed Experiment038 quality and corrected elapsed-time summaries, using snapshot commit `64c6bc6d0f7c488558a215e4176645d20a45fbd6` (not the old elapsed data columns).
- `references.bib`: bibliography including CirCut (Burer et al., Section 4, Procedure-CUT), GW, EVA, Barvinok--Pataki rank bounds, Burer--Monteiro theory and counterexamples, normalized-centroid rounding, fitness-landscape context, fixed-point SDP rounding, translated threshold sweeping and learned normal selection.

Build: `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex`. No numerical replay is required. The hosted workflow compiles the source, commits the generated main.pdf to the paper branch, uploads the PDF and compiler log, and never uses the university VM. Do not merge without authorization.

## Reproducibility and review

The source snapshot is [64c6bc6](https://github.com/heri-espino/maxkcut/tree/64c6bc6d0f7c488558a215e4176645d20a45fbd6). [Controlled replay](https://github.com/heri-espino/maxkcut/actions/runs/46566364302) completed successfully. The result table uses `four_method_summary.csv` (patience=300) and `runtime/seconds-mean/terminal_timing.csv` (scope=benchmark) under `results/gset/experiment038-patience300/full/refined`. The paired CHS/HS difference uses `centroid_paired_comparisons.csv`. CPU limitations are from `runtime/cpu-mean/provenance.json`. No new computations or claims of global optimality. Certified-optimum early stopping is not implemented in this version. Do not treat the literature comparison as an empirical comparison or claim priority for angular enumeration. Bibliography is a targeted review, not exhaustive; verify remaining related work and citation metadata before submission.

## Build correction

The first hosted compile (46598577651) failed at `\\bottomrule` with `Misplaced \\noalign`: the row-only input ended at a table-alignment boundary. `results-table.tex` now contains the complete table environment and is included outside the alignment. Numeric rows and all scientific content are unchanged. The workflow separately validates the PDF and publishes logs even on failure.


## Standalone rank-three hyperplane sweep tutorial

[Open in Colab](https://colab.research.google.com/github/heri-espino/maxkcut/blob/experiment038-patience300/papers/hyperplane-sweep-experiment038/hyperplane_sweep_tutorial.ipynb). All data and code are embedded; run all cells. Explicit rank 3 gives exact 3D geometry; default rank 5 compared separately. Weighted Petersen graph: exact cut 36, two optimal partitions. Seed 1 intentionally illustrates improvement from 35 to 36. Per-pass and per-coordinate EVA traces, weighted field, random hyperplane, sorted angle events, gain audits, interactive rotation, four-method patience-five demonstration and CSV/NPZ export. Hosted smoke test only; no changes to numerical benchmarks, university runner or historical results.


## Tutorial revision: rank collapse and Colab math

All notebook math uses `$...$` inline and `$$...$$` for display. The full EVA runs at dimensions 2, 3, 4 and default 5 are retained; singular-value diagnostics show near-planar convergence at every dimension. The actual 3D sweep now uses pass 3 of the rank-three run (objective about 40.147354, seed 11, cut 33→36); set DEMO_PASS=None to use the converged factor. A separate exact numerical sweep uses the converged four-dimensional factor (seed 2, cut 29→36). This preserves real 3D geometry without pretending a 4D embedding is 3D. No benchmark data are changed. Hosted notebook validation runs on push.


## Embedding-rank rationale and parallel extension

The technical section now distinguishes two results rather than conflating them:

- The **Barvinok--Pataki rank bound** guarantees the existence of an optimal extreme-point SDP solution with \(r(r+1)/2\leq n\).
- The **Burer--Monteiro generic-cost theorem** gives global optimality of second-order critical points under its regularity assumptions when \(p(p+1)/2>n\). The prescribed \(p=\lceil\sqrt{2(n+1)}\rceil\) is a conservative dimension satisfying this condition. It is not a universal certificate for every graph or every finite EVA iterate; the manuscript cites the Max-Cut counterexamples of O'Carroll et al. (2022).

The paper also documents PHS-\(B\), instantiated as PHS32: 32 independent tangent directions are swept from one frozen incumbent, all candidate cuts are validated, and a single best-of-batch update is applied. The complexity distinguishes total work from ideal parallel time and records memory-adaptive subbatching. The current E052 implementation is CPU-parallel (Numba prange plus blocked BLAS projections), not CUDA/GPU accelerated.

PHS32 is a separate extension evaluated under [Experiment052](https://github.com/heri-espino/maxkcut/tree/5ba3eb8a8c793adcf8a33305c2a2be1ea142a913). It is **not** included in the frozen four-method Experiment038 result table, and no PHS32 performance claim is made from the ongoing E052 run. The abstract, introduction, author order and broad discussion remain reserved for collaborators.
