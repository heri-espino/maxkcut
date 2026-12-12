# Experiment054 — Small exact-rounding pilot

## Motivation and scope
User requested stopping E053 G1 (run 48928476573) and testing small graphs instead. Initial push shares the E053 workflow concurrency group and requests cancellation; cancellation must be verified in Actions. No old checkpoints are deleted. New experiment uses hosted Ubuntu, not the university VM; the workload is intentionally small, and timings are comparable within this run only.

13 graphs: the existing signed Petersen (10 vertices, exact value 36) plus 12 connected unweighted Erdos-Renyi samples: n=10,15,20; probabilities .3,.7; two independently seeded replicates per cell. Connectivity is enforced by rejection; this is a pilot, not a representative benchmark. Save original integer edge lists and seeds. Each graph uses EVA-Numba at p=ceil(sqrt(2(n+1))), seed 2026, tolerance .001, 10000 sweep cap; retain full factor, rank and singular values, even if numerically collapsed. No PCA truncation.

## Protocol
Enumerate all 2^(n-1) binary partitions exactly once (first vertex fixed to 0), using signed integer arithmetic; retain all scores and optimal indices. This is a rigorous combinatorial optimum for the stored integer graph, independently verify a witness. Search strict homogeneous separators via maximum-margin LP over box-normalized directions. For n<=10 test every pattern; for n>10 search cut-descending until first verified witness or 2000 LP calls. Never call floating-point exclusions exact: H*=C* is certified only if a strict witness reaches the exhaustive integer optimum. Otherwise report numerical LP optimum or unresolved; no certified representation gap claim. Verify normalized sign labels and positive margin >1e-10. Boundary-only ties in heuristic results may differ; separate strict best. No post-rounding vertex flips.

Six existing E038 arms: GW, KMeansNM, HS, CHS, PHS32, PHS96; 30 paired initial directions, patience 300, cap 5000, natural stable stop for KMeansNM. Two Numba threads, single BLAS thread, serial trajectories. Batch sizes are directions, not threads. Preserve kernel timings excluding warmup and audits; report CPU and wall time, time to observed best, cuts, success vs exact, median/IQR, candidate and interval counts, stop reasons. Full per-start candidate arrays in 90-day Actions artifact; compact auditable traces, factors, exhaustive scores, LP diagnostics, results and source in Git. Full arrays reproducible from stored inputs and deterministic seeds; durations not bit reproducible. No merge authorized.

## Reproduce
Python 3.12; install numpy>=1.26,<2.4 scipy>=1.12,<2 numba>=0.61,<0.69 cvxpy threadpoolctl. Set PYTHONPATH=src:scripts, NUMBA_NUM_THREADS=2, OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1. Run python scripts/experiment054_small_exact.py --test; then python scripts/experiment054_small_exact.py --out results/local/e054 --archive results/local/e054-raw. Use --smoke --starts 1 --patience 5 --cap 20 to validate only signed Petersen.

## Handoff
Execution prospective until workflow completes. Read manifest per graph and aggregate; check exact optima, LP statuses, all 2340 method/start rows, and cap counts before any publication claims. If strict optimum is not certified, keep unresolved status and consider rational LP certificates later. Do not restart E053 without authorization.
