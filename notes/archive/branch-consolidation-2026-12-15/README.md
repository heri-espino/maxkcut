# Remaining branch consolidation (2026-12-15)

The user authorized merging remaining work into main. This is a preservation merge, not a new experiment. PRs 125 and 128 were merged first (126 and 127 already merged). Main base: `355e86e51cdbd95357f1bdbba9d209ec93f7ad16`. The latest harmonized ASC manuscript and completed rank-100 SNAP benchmark remain canonical. Every source tip is preserved in merge ancestry; older versions can be reconstructed using a detached worktree at the recorded SHA.

| Branch | Original tip | Status |
|---|---|---|
| experiment056-extreme-budget | `3aaea7899e47933ab489236ce74bacfbd13cbc58` | snapshot of nonterminal E056 campaign; includes E038 full/pilot history |
| experiment055-exhaustive-hyperplanes | `4a91f34d829d860eeb15b77569f554452c52e203` | includes E053 and E054 history |
| experiment052-parallel-hyperplane-sweep | `6196dffd6bdc9ea01d2cc9b00f58d74f919602de` | partial historical SNAP results |
| report/experiment056-current-dashboard | `941a488f5271b73945daa2e31a853c874aa30c60` | historical calibration dashboard |
| paper/terminal-paired-dashboard | `072acb3948bd604d51b2d3144ef299f41e60bea1` | superseded manuscript variant |
| paper/terminal-pairwise-visualizations | `3b139aba8d9a986881404341b6445f6907ee59c2` | superseded manuscript variant |
| paper/applied-soft-computing-draft | `0e9580bafcb8ccdfaf27a97dd33000be56500b12` | zero file delta; retain history |
| ci/asc-pr126-verified-merge | `0864c1796d36f7cd834aa2b9a10ca47ae607ab56` | one-time merge workflow, archive only |
| experiment038-parallel-hs96-full | `082aa6f7c0db6e09329ff7c4197918b9d9532ef3` | ancestor of experiment056-extreme-budget |
| experiment038-parallel-hs96-g1-g10 | `3929f50ccd9174b0ca0e929955899dccc0dd4eb8` | ancestor of experiment056-extreme-budget |
| experiment053-g1-global-hyperplane | `4fca09affb3dfff648d4c30410eb7ab0af83158d` | ancestor of experiment055-exhaustive-hyperplanes |
| experiment054-small-exact-rounding | `a3be89abb35aad459d4b9cc4d8e8ad954c5533fe` | ancestor of experiment055-exhaustive-hyperplanes |

## Evidence
- E038 fresh-EVA PHS96 run 48917387138-1 contains all 71 graphs and 30 starts (2,130 trajectories according to its coverage file); it is separate from the canonical manuscript's fixed-factor evidence. Conflicting prior pilot tree retained at its exact SHA under source/.
- E053 was interrupted. E054/E055 small-graph exact-rounding evidence preserved under results/small, with original scripts and protocol notes. Do not conflate floating-point separator classifications with exact infeasibility.
- E052 additional partial SNAP archive restored without overwriting the later rank-100 campaign.
- E056 current branch snapshot includes calibration, source and historical reporting. Run 49021274543 was queued/nonterminal at audit and some jobs failed. This is not completion of the ten-million-direction study. No action on its live branch, jobs or university machine. Future commits must be integrated separately.
- E057 was cancelled; its workflow is inert and it has no validated completed full-rank result.
- Old workflows and manuscript alternatives are stored under source/, not activated. The historical branch tips and per-object mappings are recorded in [manifest.json](manifest.json). Reproduce from original tip and verify factor, graph, RNG, software and raw data checksums. External machine archives, Git LFS payload availability and expired Actions artifacts are not verified by this merge. No old deletions applied. No branches deleted.

Next: use main as the starting point for a newly authorized 31-start protocol; audit seed and factor compatibility first. No E059 execution has been started.
