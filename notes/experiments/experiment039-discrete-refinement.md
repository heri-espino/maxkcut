# Experiment039 — discrete refinement of frozen Experiment038 solutions

Status: prospective. Branch based on completed E038 report revision 7b8a1f2df90d1fa86d094f20d3e3657442d9ffa5. No new EVA/SDP, no previous numerical archive writes. Target runner PCAG103A-13 only; synthetic hosted tests precede Windows compute; the five-graph pilot must pass before full. Original archive E037 run 46065620135, E038 run 46099945409 attempt 3. Preserve both.

## Design and controls

Recover exactly 71 graphs × 30 starts × 3 rounding methods (repeated GW, random sweep, spherical KMeansNM). Verify original graph, E037 and E038 source manifests and NPZ SHA-256, reconstruct best prefix/extension labels (earliest max) and compare their independent signed-edge rescore with E038 patience-300 per-start CSV. Five pilot graphs G1/G6/G11/G14/G72 also have 30 uniform random-label starts each. This yields 6,540 total starts, 52,320 arm outcomes (45,780 non-control refinement calls), no new EVA. Pilot outputs reused in full. 16 requested graph workers capped by CPUs/tasks, one BLAS/Numba thread. Budget: one wall-clock second per non-control arm/start; common deadline after start scoring; stop early at local optimum where appropriate, one-operation deadline overrun allowed. JIT warmup, entropy computation, and loading archives outside budget. Report measured time and operation counts; fixed seeds but time-limited trajectories need not be bitwise identical. No data-driven arm changes after pilot. Pilot is a correctness gate, not performance selection.

## Arms

- None: unmodified E038 starting partition.
- Greedy: largest positive signed single-vertex gain; stop at 1-flip optimum or budget.
- Pair: greedy then scan every adjacent edge pair for positive joint gain; nonadjacent pairs cannot improve from a 1-flip optimum. Repeat after atomic acceptance.
- Tabu: highest admissible signed gain, including negative moves; randomized finite tenure and aspiration for new best.
- Adaptive perturbation: BLS-inspired variant (not faithful published BLS); greedy local optimum then perturb via mainly high-gain and some random flips, adaptive strength under stagnation.
- Relink: greedy ascent then greedily flip differing vertices toward an aligned guide drawn from top 10 of same initializer's 30 saved solutions; retain best and repeat.
- Entropy block: align signs to best archived partition, calculate binary entropy across 30 starts. At each 1-flip optimum sample 12 vertices without replacement, weights entropy + 0.05; exact Gray-code search over 4,096 subset flips, accept strict positive gain, repeat greedy.
- Random block: identical exact subproblem and seed namespace, uniform vertex selection. Wall budget equal, actual blocks may differ.

Every strict incumbent stores original cut, packed labels, elapsed time and move count; atomic per-start checkpoint and independent signed text-edge rescore of every recorded incumbent. Current worsening moves aren't archived individually. All methods retain at least initial quality. Certified bounds must not be exceeded. Uncertified reference exceedances are candidates only. This is not a claim of novelty, or a faithful reproduction of BLS/tabu/path relinking literature. Compare best-of-30 and mean-of-30, graph-level paired contrasts (nominal bootstrap), entropy ablation, per-graph charts, time and random controls. No equal total pipeline time claim.

## Reproduction and storage

Use existing maxkcut Conda, run from repository root. Hosted validation: python scripts/experiment039_discrete_refinement.py --phase test. Windows: invoke the same script with --phase pilot then --phase full --workers 16 --seconds 1 --source37 <E037 archive> --source38 <E038 archive> --archive <E039 archive>. Run ID keyed archive under %USERPROFILE%/maxkcut-archives/experiment039/run-RUN_ID; retry same job to reuse checkpoints. Source hashes, archive sizes and SHA-256, full per-start CSV and raw improvement labels retained on VM; hosted report receives only per-start table and manifest, publishes standalone STIX2 PDF and compact LaTeX project. No large raw Git/LFS publication. Do not merge without authorization. See workflow for actual run status. No numerical conclusions until completion and verification.
