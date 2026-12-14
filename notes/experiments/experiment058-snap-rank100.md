# Experiment058 — SNAP fixed-rank EVA, rank 100 primary

Authorized 2026-12-14: stop E057 run 49358931111 on PCAG103A-13, retain its durable archive, prioritize p=100 for the large-graph manuscript, and compare with the prescribed rank in a short appendix. E057 is an interrupted investigation, not completed evidence. No merge, no changes to E056 or the active paper.

## Design
Rank 100 for the 15 SNAP/DIMACS10 graphs in E041's verified graph specification; Great Britain first, then other large road/mesh graphs. After the primary campaign, rank 25 and 50 on Great Britain as sensitivity controls. Fixed sequential E042 Numba EVA, Float64, seed 2026, angular tolerance 0.001, maximum 10000 sweeps, time target 1200 s checked at completed 10-sweep checkpoints. Actual times may overrun; initialization/JIT excluded from reported solver clock, earlier checkpoint IO included. Preserve actual timing rather than claim exact reproduction of MATLAB. 30 independent Gaussian GW directions (seed 2027) per frozen factor, independently verify winning cut. This is a factor + baseline campaign; six-method rounding remains a separate phase on those same frozen factors. No discrete local search. Low-rank objective not an SDP upper bound.

Read-only checksum verification of E041/E057 graph cache; new downloads if necessary. Isolated environment and durable archive %USERPROFILE%/maxkcut-archives/experiment058/snap-rank100-v1. Atomic uncompressed NPZ checkpoints, per-rank folders and compact receipts. Resource checks fail closed, continue other graphs on individual errors; no deletion of previous work. Rerun same source on same machine to resume. Preserve full factors on VM, compact evidence on branch; external backup still needed before university storage cleanup.

## Reproduce
From root with environment-eva047.yml, PYTHONPATH=src;scripts (Windows), python -u scripts/experiment058_snap_rank100.py run --archive <archive> --summary <summary>. Hosted synthetic test: python scripts/experiment058_snap_rank100.py test.

## Appendix plan
Compare rank 100 vs available historical prescribed-rank factors (E047–E052) with exact graph hashes, objective, elapsed time, actual sweeps, feasible cut and reference ratio. Historical solver/budget/precision differences mean this is descriptive, not an isolated rank effect. A controlled comparison requires same backend, seeds, budgets and rounding on both ranks; do not rerun impossible prescribed ranks. E044 already documents rank25 vs prescribed rank on five graphs. Published Table 3 ranks 25/50/100 are external benchmarks using Yurtsever rounding, not our GW. Report missing/failed/cancelled arms explicitly. No rank-specific values published for adaptive until Table 3 graph-dimension discrepancy is resolved.

Source: Gonzalez-Torres et al. (2026), Results in Control and Optimization 24, 100759, Table 3 pp. 13–15, DOI 10.1016/j.rico.2026.100759.

## Findings
Pending execution and independent audit. Do not insert unmeasured values into the manuscript.

## Execution and recovery, 2026-12-14
Run 49395791280 confirmed E057 run 49358931111 cancelled and passed hosted synthetic/compile tests. The exact PCAG103A-13 factor job 152032449640 failed before downloading the source because the concurrent-process guard detected a numerical Python process. Its identity was not logged. No E058 solve began; the report job had no receipts. Revision 675ba8d permits stopping only surviving Python commands containing the E057 driver, factor subcommand and exact authorized E057 archive after the GitHub run is terminal; all unrelated numerical processes remain protected, and the runner guard now emits a compact PID receipt. No E057 archive files are deleted, but any last uncommitted sweep may be lost. No numerical results are claimed until the new run produces verified receipts. E044's frozen partial appendix evidence has been added (both rank arms only for Amazon and DBLP, eight paired mean contrasts).
