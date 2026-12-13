# Frozen parallel-study data

Files copied by Git blob identity from published source snapshots, no reruns.

- HS32: e5c004c35d445a4b495eeb4f86cf4705e6e378a7 (`results/gset/experiment038-patience300/full/refined/parallel-hs32/`), historical frozen factors, PCAG103A-13, 71 x 30.
- Six-arm HS96: 082aa6f7c0db6e09329ff7c4197918b9d9532ef3 (`results/gset/experiment038-patience300/full/refined/parallel-hs96-fresh-eva/run-48917387138-1/`), fresh common factors, PCAG103A-15 per inspected manifests, all 71 graphs, 30 starts each; includes G1–G10 from run 48864513493. The full report is not merely the remaining 61 graphs. `hs96_per_start_policy.csv` is the archived compact policy table, not raw partition trajectories; inspect upstream manifests for factor hashes, raw archive locations and source code identities. `analyze_parallel.py` checks coverage, paired initials, all policy records and terminal graph summaries; it does not rerun or independently rescore raw partitions. The original source figure is copied unchanged. Separate historical and fresh-factor protocols; do not infer equal-resource speedups.
