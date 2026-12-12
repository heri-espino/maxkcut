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
