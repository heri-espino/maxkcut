# Experiment061 — Biq Mac native Max-Cut: bounded six-method pilot

## Scope and motivation

Add a third *independent benchmark cohort* after G-set (71) and SNAP/DIMACS10 (15); use **only** the Biq Mac `Mac/` native Max-Cut instances, never the `Biq/` binary quadratic programs. Official catalog: https://biqmac.aau.at/biqmaclib.html ; official table of optima/bounds: https://biqmac.aau.at/biqmaclib.pdf (Wiegele, September 2007).

The official native Max-Cut collection contains **178 instances**: g05 30, pm1s 20, pm1d 20, wd 30 (files w01/w05/w09), pwd 30 (pw01/pw05/pw09), t2g 9, t3g 9, ising2.5 15 and ising3.0 15. **Not all source files are legitimate graph instances**: ignore empty `pm1s_40.0` and auxiliary `.matlab` copies. Keep signed and real-valued edge weights. Zero-weight input rows count toward original file m but are removed from the canonical CSR; verify nonzero edge counts separately.

## Current stage: validate and pilot; no full numerical campaign yet

An automatic push-triggered workflow first runs a hosted dataset audit, SHA-256 fingerprints all official 178 graphs and uploads the exact official `mac_all.tar.gz` input. Only after the audit succeeds does the numerical pilot run on **PCAG103A-15**, verifying its `action-runner-maxkut` runner name and labels, and refusing concurrent research jobs. This does **not** rerun G-set or SNAP.

The pilot is a deliberately bounded first gate: the lexicographically first member of g05, pm1d and t2g (three distinct weighting/topology families), each with **two paired starts and six methods**, hence **36 expected paths**. All paths from one graph/start share the same initial normal, EVA factor and initial cut. The six arms are GW, KMeansNM, HS, CHS, PHS32 and PHS96. Use actual historical E058/E052 exact signed-weight rounding kernels; no new solver invention. Set EVA rank to `ceil(sqrt(2(n+1)))`, floating-point factor, convergence tolerance 1e-3, reproducible EVA seed 2026, checkpoint every 10 sweeps.

Rounding setup: seed `[2026,61,graph_index,start]`, patience 300 unsuccessful proposal directions for sequential arms or 300 unsuccessful batches for PHS32/PHS96, max 5000 rounds, wall safety cap 1200 s per path, and raw SHA-identified checkpoint archives. KMeansNM may terminate at label stability. The six arms do not consume equal computational time/directions; do not characterize terminal rankings as equal-budget controlled speedups. Preserve actual wall/CPU timings.

## Storage and provenance

The official downloaded `mac_all.tar.gz`, input text graphs, EVA factors and raw per-path NPZ checkpoints are stored **outside the GitHub checkout** on the university VM at:

`%USERPROFILE%\maxkcut-archives\experiment061\biqmac-native-maxcut-v1\`

Hosted dataset audit and compact pilot outputs are uploaded as separate GitHub Actions artifacts with 90-day retention. Every compact trajectory carries measured cuts, incumbent cuts, wall and CPU nanoseconds, directions and intervals, plus path-level and input/factor hashes in the receipt. The VM archive must be backed up to durable external storage before any VM cleanup; GitHub Actions artifacts alone are not permanent.

## Next acceptance gates before a 178-instance × 30-start × 6-method campaign

1. Verify that hosted audit **actually succeeded**, 178 graph hashes/metadata agree, and source URLs resolve.
2. Verify the Windows physical-runner guard, environment and historical six-method self-test.
3. Verify all 36 pilot paths complete without invalid signed scores, EVA factor anomalies, or unsupported budget accounting.
4. Verify published reference table entries, separating **certified optima** from unverified lower/upper bounds; zero/negative reference normalizations must not be assumed.
5. Estimate VM runtime, disk and candidate event archive sizes, then implement an **incrementally sharded, resumable 30-start full campaign** without rerunning successful pilots or colliding with other work.
6. Publish a full verification manifest and 15 pairwise Holm-adjusted graph-level tests only after complete coverage, never from the 3-graph pilot.

## Critical implementation limitations

- Original source bytes are not committed due to archive size; SHA-256 receipts and source URL define their identity until replicated to durable storage.
- The pilot uses 3 graph families and 2 starts, so it cannot establish the final 178-graph statistical conclusions.
- A push-triggered workflow is used because the GitHub connector currently exposes read access to Actions and rerun-failed-job controls but no explicit new workflow-dispatch action.
- If Actions is queued or a job fails, inspect run logs; a pushed workflow is **not** proof that a numerical experiment finished.
- Work on branch `experiment061-biqmac`; open a separate PR after validation; **do not merge without user authorization**.
