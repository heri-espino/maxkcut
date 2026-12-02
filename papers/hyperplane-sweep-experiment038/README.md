# Hyperplane sweep technical contribution (Experiment038)

Short, editable LaTeX draft for integration into the collaborative manuscript. The abstract, introduction, author order and broader discussion are intentionally left to the collaborators. This is distinct from the historical `papers/hyperplane-sweep` Experiment025 manuscript, which remains unchanged.

## Files and build

- `main.tex`: standalone wrapper; use `technical.tex` directly in the larger manuscript.
- `technical.tex`: mathematical formulation, exact open-interval sweep, gain derivation, pseudocode, complexity, tangent policies, methodological prior-art comparison, matched benchmark and limitations.
- `results-table.tex`: extracted from committed Experiment038 quality and corrected elapsed-time summaries, using snapshot commit `64c6bc6d0f7c488558a215e4176645d20a45fbd6` (not the old elapsed data columns).
- `references.bib`: bibliography including CirCut (Burer et al., Section 4, Procedure-CUT), GW, EVA, normalized-centroid rounding, translated threshold sweeping and learned normal selection.

Build: `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex`. No numerical replay is required. The hosted workflow compiles the source, uploads main.pdf and the compiler log, and never uses the university VM. Do not merge without authorization.

## Reproducibility and review

The source snapshot is [64c6bc6](https://github.com/heri-espino/maxkcut/tree/64c6bc6d0f7c488558a215e4176645d20a45fbd6). [Controlled replay](https://github.com/heri-espino/maxkcut/actions/runs/46566364302) completed successfully. The result table uses `four_method_summary.csv` (patience=300) and `runtime/seconds-mean/terminal_timing.csv` (scope=benchmark) under `results/gset/experiment038-patience300/full/refined`. The paired CHS/HS difference uses `centroid_paired_comparisons.csv`. CPU limitations are from `runtime/cpu-mean/provenance.json`. No new computations or claims of global optimality. Certified-optimum early stopping is not implemented in this version. Do not treat the literature comparison as an empirical comparison or claim priority for angular enumeration. Bibliography is a targeted review, not exhaustive; verify remaining related work and citation metadata before submission.

## Build correction

The first hosted compile (46598577651) failed at `\\bottomrule` with `Misplaced \\noalign`: the row-only input ended at a table-alignment boundary. `results-table.tex` now contains the complete table environment and is included outside the alignment. Numeric rows and all scientific content are unchanged. The workflow separately validates the PDF and publishes logs even on failure.


## Standalone rank-three hyperplane sweep tutorial

[Open in Colab](https://colab.research.google.com/github/heri-espino/maxkcut/blob/experiment038-patience300/papers/hyperplane-sweep-experiment038/hyperplane_sweep_tutorial.ipynb). All data and code are embedded; run all cells. Explicit rank 3 gives exact 3D geometry; default rank 5 compared separately. Weighted Petersen graph: exact cut 36, two optimal partitions. Seed 1 intentionally illustrates improvement from 35 to 36. Per-pass and per-coordinate EVA traces, weighted field, random hyperplane, sorted angle events, gain audits, interactive rotation, four-method patience-five demonstration and CSV/NPZ export. Hosted smoke test only; no changes to numerical benchmarks, university runner or historical results.


## Tutorial revision: rank collapse and Colab math

All notebook math uses `$...$` inline and `$$...$$` for display. The full EVA runs at dimensions 2, 3, 4 and default 5 are retained; singular-value diagnostics show near-planar convergence at every dimension. The actual 3D sweep now uses pass 3 of the rank-three run (objective about 40.147354, seed 11, cut 33→36); set DEMO_PASS=None to use the converged factor. A separate exact numerical sweep uses the converged four-dimensional factor (seed 2, cut 29→36). This preserves real 3D geometry without pretending a 4D embedding is 3D. No benchmark data are changed. Hosted notebook validation runs on push.
