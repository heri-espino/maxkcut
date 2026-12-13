# SNAP/DIMACS10 historical consolidation (2026-12-13)

**Decision:** retire the incomplete SNAP campaign as active research; preserve the experimental evidence and reproduction paths. No new numerical execution or manuscript revision is authorized by this consolidation. User approved consolidation into main and documentation for future agents. E056 extreme-budget continuation is a separate active study; protect its branch and workflow.

## What happened
| Stage | Status and evidence |
|---|---|
| E041–E049 | Exploratory rank selection, memory, precision, EVA and rounding variants. Preserve their distinct protocols and partial results. |
| E050 | Hybrid EVA workflow [48170444125](https://github.com/heri-espino/maxkcut/actions/runs/48170444125) succeeded at workflow level; inspect receipts for per-graph coverage. |
| E051 legacy | Run 48248094223 cancelled; explicitly retired in 48250955380; PR #105 closed. |
| E051 CPU32 | Run [48250931891](https://github.com/heri-espino/maxkcut/actions/runs/48250931891) reports 6/6 expected solver jobs converged (Amazon, DBLP, Delaunay n21, RGG n21, RGG n22, YouTube); this is the recorded stopping criterion, not proof of global optimality. |
| E052 | Read-only PCAG15 recovery [48842143973](https://github.com/heri-espino/maxkcut/actions/runs/48842143973) succeeded. The partial report documents three graphs without frozen factors, four BI21 graphs without included rounding and two incomplete PCAG graphs. |
| Infrastructure | PCBI102-35 bootstrap failed (47953380927, PR #102 closed); PCBI102-21 succeeded (48162033433). |

At the audit, run [48679199695](https://github.com/heri-espino/maxkcut/actions/runs/48679199695) had NLR queued, hugetrace and AS365 failed, hugetric cancelled. Recheck actual individual jobs before cancellation/branch deletion. No current SNAP computation was found executing. E056 run [49021274543](https://github.com/heri-espino/maxkcut/actions/runs/49021274543) showed running individual jobs despite a queued workflow status. Never cancel or delete E056 as part of SNAP cleanup.

## Where to find things
- [SNAP partial results](../../results/snap/README.md), [PDF](../../results/snap/SNAP_Partial_Report.pdf), [LaTeX](../../results/snap/latex/README.md). Preserve the PDF as-is; latest report workflow 48850113301 failed validation, so do not claim a validated final publication.
- `src/` and `tests/` remain the canonical library and tests. `results/gset/` remains the completed G-set evidence; `papers/` remains unchanged.
- Experiment-specific historical scripts, configs, protocols and machine docs are available at their original paths where there was no collision with main. These are historical, not promoted to the canonical algorithm library.
- [Archive](../archive/snap/README.md): source snapshots, alternate blob versions, and original YAML in an inert location; no old workflow is installed into the live .github/workflows directory. Root environment and current documentation are not replaced.
- Every source branch tip is retained in the two archival commits' ancestry. The two manifests map original branch/path/SHA to archive destination. Report snapshot takes precedence for duplicate paths, then E052 recovery, then other audited branch tips. Variants remain addressable by SHA. Distinct file versions are not silently overwritten.

## Recovery and future work
1. Read AGENTS.md, RESEARCH_HANDOFF.md, this note, the original protocol and coverage receipts. For exact historical reproduction, use a separate worktree: `git worktree add --detach ../maxkcut-snap-recovery <source_commit>` using the commit in the manifests. Never execute an archived workflow from main by accident.
2. Verify the graph checksum, factor manifest, rank, precision, seed, method, budget, stopping reason and hardware. Do not combine unmatched protocols or claim incomplete paths are completed; missing factors/rounds are missing, not zero.
3. Physical PCAG103A-13, PCAG103A-15, PCBI102-21 and PCBI102-35 storage and runner registration were not inspected. Local-only factors/checkpoints and Git LFS payload availability require separate verification; Git blob integrity alone is insufficient. Back up these data before deregistering machines, cleaning worktrees or deleting archives. Artifacts may expire.
4. Do not restart an old experiment just to clean the repository. If SNAP research is resumed, obtain fresh authorization, use an isolated environment, record explicit provenance, and use the next unused sequential experiment number.
5. Only delete a remote branch after checking exact head SHA, reachability from main, open PR head/base dependencies and nonterminal jobs. Never delete main or E056; no force pushes. Keep any branch with concurrent edits or active/queued jobs. Close superseded PRs after the archive is merged and note the replacement. Do not assume a closed PR implies a deleted branch.
6. Never alter the canonical manuscript or submission ZIP for repository maintenance. The existing paper describes SNAP as pending; archive publication is not a new scientific claim.
