## Active manuscript: double-column CAS only

The sole active Applied Soft Computing manuscript is [main.pdf](main.pdf), built from `main.tex` (Elsevier `cas-dc`) and `sections/`. User requested the two-column format and a denser extended-budget subsection. E056 calibration details and original figure remain in the frozen supplementary dashboard; the paper uses nested 10K–10M budgets on the six matched graphs and the seven-graph historical target attainment. All numerical archives are unchanged. The previous single-column draft and ZIP under `els-cas-templates/` are **historical snapshots only**, preserved for reproducibility, not active submission files; do not rebuild them. Earlier double-column version is preserved at commit `b3f1500653f892fa7048559c52ce618faa75cefe`. Build with `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex` in this directory, or the hosted `compile-applied-soft-computing-e056.yml` workflow. User authorized main publication; no new numerical work. Author declarations and final visual review remain required.

## Historical notes (superseded format decisions)

## Experiment056 update (2026-12-13)

Both Applied Soft Computing entry points now use the verified E056 evidence. The canonical single-column submission (`els-cas-templates/main.pdf`) was published in commit `9bd74c7e045ce3249c36a644f94aa36b636f84ff` (run 49081133735, 25 pages). The root double-column article retains its own original methodology, earlier sections and figures, and adds E056 calibration and interim 10M subsections, a fixed six-graph nested-budget table, and revised abstract, discussion and conclusion. Original root article is preserved at `9bd74c7e045ce3249c36a644f94aa36b636f84ff`. The two versions must not be pooled or treated as identical drafts. E056 sources and report: [`../../results/gset/experiment056-extreme-budget/interim-10m/`](../../results/gset/experiment056-extreme-budget/interim-10m/). No new numerical runs. User authorizes publication to main. The new root PDF and refreshed canonical source ZIP are built by hosted CI; verify workflow completion before treating the root PDF as current.

# Section-by-section development plan

This is the expanded CAS working draft, not the withdrawn manuscript. Each numbered file in sections/ owns one section. Edit individual files and compile main.tex. Keep original theoretical and numerical evidence immutable. The current draft restores all 15 original theorem/lemma/proposition/corollary blocks and 6 algorithm listings (three original sweep algorithms plus the GW, KMeansNM and CHS descriptions).

| File | Purpose | Next scientific work |
|---|---|---|
| 01-introduction | Problem, research question, contributions | Finalize claims after pending experiments |
| 02-related-work | GW, rank-two predecessor, clustering, hybrid optimization | Verify bibliography against DOI exports and deepen nearest-method comparisons |
| 03-problem-and-relaxation | Signed objective, SDP, EVA, rank bound | Add final factor diagnostics and solver provenance |
| 04-hyperplane-geometry | Arrangement, projective sphere, crossings | Add explanatory geometric diagram if needed |
| 05-exact-arc-search | Incremental gains, event scan, exactness, cost | Review floating-point event tolerances against implementation |
| 06-directional-search | Random and centroid-guided search, probabilities | Add empirical direction-policy ablations |
| 07-parallel-search | Synchronous batch algorithm, work/span | Integrate verified 32/96 batch studies and matched parallel GW |
| 08-directional-optimality | Representable family and fitness landscape | Quantify remaining representable gap where feasible |
| 09-approximation-guarantees | Signed shifted GW bounds | Add certified dual bounds if available |
| 10-experimental-methodology | Baselines, paired seeds, hardware, statistics | Reconcile final manifests, CPU/RAM and stopping rules |
| 11-computational-results | Full archived sequential findings, all four vector plots, time profiles and bounds | Add verified PHS/SNAP/DIMACS10 results and per-graph summaries; no invented outcomes |
| 12-discussion | Limitations and practical implications | Compare end-to-end refinement and independent factors |
| 13-conclusions | Supported findings | Rewrite once final evidence is available |
| 14-declarations | Author approval and availability | Resolve every placeholder before submission |

## Future experiment integration
Keep each study's factor SHA, graph IDs, reference snapshot, seeds, actual solver convergence, proposed/finished attempts and wall/CPU clock scopes explicit. Separate common-time quality from patience-based terminal quality. For batch policies record individual proposals and completed batches; never credit candidates before completion. Preserve the existing Experiment038 sequential evidence as a frozen reference; do not silently replace it with a different protocol. Planned large-graph parameters inherited from the historical manuscript are provisional, not claims of a completed experiment. No new experiments were run for this editorial revision.

## Layout and verification
The Elsevier CAS double-column class and bundled files remain unchanged. Full-width figures/tables are used to accommodate labels and uncertainty intervals. The original mathematical statements are preserved; further line breaks may be needed in two columns. Inspect compile logs and every rendered page; do not equate a successful build with submission readiness. The author guide, author list and declarations remain to be confirmed.

## Completed parallel results integration

Archived HS32: e5c004c35d445a4b495eeb4f86cf4705e6e378a7, run 48756194938, historical frozen factors on PCAG103A-13. Fresh-EVA six-arm study: 082aa6f7c0db6e09329ff7c4197918b9d9532ef3, run 48917387138 includes first ten from 48864513493 plus remaining 61. Inspected manifests report PCAG103A-15, not PCAG103A-13. The complete coverage JSON and 426 per-graph rows show 71 x 30 x 6; G1 per-start policy means independently recomputed. The full archived compact policy CSV (11.9 MB) and per-graph CSV are linked by exact Git blob identity and validated by analyze_parallel.py in hosted CI before compilation; no new optimization. The paper's six-arm pointwise CIs are newly computed with a common 10,000-graph-resample LCG (seed 3801), distinct from historical bootstrap. The apparent numerical agreement of the first five terminal means with the historical study is not proof of factor identity: preserve the two study labels and do not pool them. Full policy audit and PDF build must succeed before publication. Raw factor/partition archives not independently re-audited here. Equal-resource comparisons, final large-network outcomes, visual layout review remain pending.

## Symmetric six-method report

User requested all six methods, all 15 pairwise comparisons, updated Figures 1–4 and terminal quality–cost plot; no special focus on either parallel method. Source: fresh-EVA archive 082aa6f7c0db6e09329ff7c4197918b9d9532ef3, run 48917387138-1, all 71 graphs. Copy only compact trajectories.npz and manifest.json by existing Git blob identity (no raw factors or solver reruns). Hosted reporting avoids occupying a university runner. build_six_method_report.py validates hashes and terminal policy, reconstructs common-budget curves for evaluation/wall/CPU/round axes, computes paired 10k graph bootstrap and all 15 contrasts, saves vector PDFs, PNGs, numerical CSV/NPZ and LaTeX tables. CI generates and commits outputs with compiled main.pdf only if validation passes. Original figures and historical reports remain untouched. Current manuscript has no new controlled speedup claim. Before claiming the new PDF is current, verify report/compile job success and generated output commit.
