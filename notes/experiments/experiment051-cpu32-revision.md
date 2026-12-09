# Experiment051 — unified 32-thread production continuation

User requested retirement of competing/outdated workflows on 2026-12-09. Reuse both confirmed runner labels: PCAG103A-13 / pcag103a-13 (five original E043 Float64 graphs), PCAG103A-15 / eva-memory-64gb (RGG n2 22, existing hybrid CUDA backend with scaled Int16 storage). Exact physical machine guards retained. Both invoke scripts/experiment051_cpu32.py and request 32 logical CPUs, bounded by actual processor count; BLAS thread limit one. No additional labels required. The original E051 solver, config and E050 kernel source contents were checked byte-for-byte identical across the two branches, so the checkpoint identity is unchanged. GPU Float64 support and use of Intel integrated graphics remain outside scope.

## Preserved progress
Original E051 run 48248094223 completed Amazon (rank 819, sweep 370, cumulative time 1293.344 s, objective 736787.7311447863, SHA 67701fb4eab02bd3d5df6eb732f2f32d6ae1d42e77392c3292c5c331029336f2) and DBLP (rank 797, sweep 295, 1280.468 s, objective 727005.8972422899, SHA 18371405b22b959a80c475fa91ced21d45c784da5c75d430a4840f94f1207b28). Both reached objective-window convergence; verified in completed logs and uploaded receipts. Reuse these exact final factors, not recomputation for thread count. Delaunay and RGG n2 22 were active at audit; on cancellation resume latest valid committed snapshot if present, otherwise pinned E043/E047 baseline. Uncommitted work since last snapshot may be lost. Report effective CPU thread count; do not attribute mixed-thread time to a single hardware setting. Local archive and all historical artifacts preserved.

## Retired queues
- E048 rounding run 47594792126: retired by replacing branch workflow with a nonnumerical retirement receipt in the same concurrency group, cancel-in-progress true. It uses old E043/E047 factors and has incorrect routing. Do not rerun for final study.
- Original E051 run 48248094223: superseded using its own group and retirement receipt, after starting unified replacement.
- Earlier CPU32-only run 48250249286: superseded by unified workflow in the same experiment051-cpu32 group.
- E050 run 48170444125 remains separate, paused awaiting PCBI102-21. Four converged embeddings; one interrupted, three queued including guarded RGG. RGG ownership is PCAG-15; avoid later duplicate work or transfer unless needed. The current E050 workflow was not changed or cancelled.

No rounding, no benchmark, no rank reductions; five cumulative hours or convergence. Same 15-minute snapshots. No merge. Cancellation and actual runner execution must be verified via Actions; a retirement commit alone is not proof of cancellation.
