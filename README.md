**Experiment052 v4 — one paired seed per graph:** [Protocol](notes/experiments/experiment052-parallel-hyperplane-sweep.md). One deterministic start (index 0) shared by five methods on each of 12 frozen graphs: 60 trajectories, versus 2,880 in v3. Reuse existing graph files and full-rank EVA factors; no graph generation or SDP solve. Serial patience 10; Parallel HS32 patience 10 batches / 320 directions. Descriptive outputs only: observed cuts, runtimes and trajectories; no seed-level CI/IQR or significance claims. New v4 archive, preserve v3 artifacts, separate PCAG/PCBI workflows. No merge.

**Experiment052 v3 (historical, 48 paired starts) — PCBI102-21 activation (2026-12-10):** [PCBI-only launcher](.github/workflows/experiment052-rounding-pcbi.yml) and [protocol](notes/experiments/experiment052-parallel-hyperplane-sweep.md). Four frozen E050 graphs, 960 trajectories, 96 two-start shards on third VM; same v3 serial patience 10 / HS32 patience 10 batches, same code, factors and checkpoints. Separate PCBI concurrency group; existing PCAG run untouched. No new SDP, no merge. Live validation pending.

**Experiment052 v3 — serial patience 10, Parallel HS32 patience 10 batches:** [Revision and historical protocols](notes/experiments/experiment052-parallel-hyperplane-sweep.md). Parallel patience is 320 individual directions in ten consecutive unsuccessful 32-direction batches; strict improvement resets the count. Serial GW/HS/CHS patience remains 10, KMeansNM unchanged; joint horizon still counts individual directions. Same seeds, factors, machines, 32 threads and five methods. New protocol and isolated `five-methods-patience10-batch10-v3` archive; preserve v1/v2 results, supersede only old PCAG rounding queue. Added explicit batch-patience regression test. No EVA recomputation, no merge; validation pending.

**Experiment052 v2 — patience 10 (historical):** [Revision and original protocol](notes/experiments/experiment052-parallel-hyperplane-sweep.md). User requested shorter rounding; stochastic patience 10 individual directions, HS32 stops at first failed 32-direction batch, KMeansNM unchanged. Same 48 paired starts, five methods, full-rank frozen factors, 32 threads, joint horizon and eight PCAG graphs. Separate `five-methods-patience10-v2` archive and protocol, preserve v1 results/checkpoints; existing concurrency supersedes only the old PCAG queue. Added stopping-rule test. No new EVA, no merge; production validation pending.

**Experiment052 v1 (historical):** [Five-method rounding with exact Parallel HS32](notes/experiments/experiment052-parallel-hyperplane-sweep.md). Freeze the 12 verified extended full-rank factors; push starts eight PCAG graphs, PCBI scope deferred until available. 48 paired starts, five methods, 32 tangent sweeps from same incumbent, Numba parallel arcs and batched BLAS, adaptive memory, 100 proposal patience / 1000 and 100s joint horizon, full scalar trajectories and checkpoints, partial-aware reports. No SDP recompute, no rank reduction, no merge. Numerical results pending.

**Experiment049 (2026-12-07):** [Parallel CPU/GPU EVA convergence](notes/experiments/experiment049-parallel-eva.md). Eight remaining graphs, full recommended rank, scaled int16, proper-color parallel updates, CUDA streamed neighbor batches, Numba parallel CPU backend, adaptive host RAM reclaim, 20-sweep objective convergence window, no rounding. E048 completed factors preserved, separate archive. GPU validation and VM run pending. No merge.

**Experiment048 — SDP-only convergence (2026-12-05):** [protocol](notes/experiments/experiment048-eva-convergence.md). Ten E047 graphs, original full recommended rank/precision/memory controls, five cumulative hours or angular convergence; copy and continue verified E047 factors, independent E048 archive and hourly recovery snapshots, one graph per VM job. No rounding; shared concurrency supersedes E047. Validation and numerical results pending. No merge.

**Experiment047 recovery (2026-12-05):** Run 47450244994 partially completed three audited factors (rgg_n_2_22, liveJournal, M6); adaptive hit a Windows ctypes scoping bug, followed by six RAM-budget rejections. The recovery fixes trim, verifies exact old-source provenance, isolates graphs in subprocesses, and retains the same archive, runner, rank and 40 GB/8 GiB controls. See [recovery and protocol](notes/experiments/experiment047-recommended-rank-40gb-outofcore.md). New run and rounding remain pending validation; no merge.

**Experiment047 — full recommended-rank EVA under 40 GB RSS (out-of-core):** [protocol](notes/experiments/experiment047-recommended-rank-40gb-outofcore.md). Preserves p=ceil(sqrt(2(n+1))) for all ten graphs not completed in E043; no rank reduction. Stores row-scaled int16 coordinates plus float32 row scales in persistent .npy memory maps; all EVA fields/objectives/acceptance calculations remain float64. Blockwise initialization, validation, sweeps, objective audits and rounding projections; no full float64 factor reconstruction or duplicate full-size checkpoint. Memory policy: 32 GB soft trim target, 40 GB enforced per-process working-set/RSS ceiling, 80% of live available-RAM planning budget, 8 GiB system reserve, and 24 GB mapped-factor cache budget. The Windows API now uses a positive 1 MiB minimum, QUOTA_LIMITS_HARDWS_MAX_ENABLE=0x4, and read-back verification; the 40 GB cap is applied to EVA and every rounding worker. Ten factor files require about 337.3 GB plus 20 GiB reserve (about 358.8 GB free disk). 48 paired starts × four methods × ten graphs = 1,920 trajectories; up to 24 RAM-aware rounding workers. Dedicated action-runner-maxkut / PCAG103A-15; isolated maxkcut-eva047 Conda environment and archive. Previous run #47398204630 failed before EVA because the Windows API was called with a zero minimum and the wrong flag. Fix committed as 4435fadb; hosted tests passed on run #47450055994, but its Windows checkout then failed because cone-mode sparse checkout treated environment-eva047.yml as a directory. Workflow fix committed as 82ef589; new run #47450244994 is validating. E045 run #47367494567 completed all five rank-1813 factors; E046 run #47389512631 correctly rejected adaptive at recommended rank 3693 because its estimated 64.00 GB working set exceeded the live 46.76 GB planning budget. No E047 factors or rounding results are claimed yet. No merge.**Experiment046 — ten remaining recommended-rank graphs, mixed-precision EVA + rounding:** [protocol](notes/experiments/experiment046-recommended-mixed-precision.md). Experiment043 coverage confirms Amazon, DBLP, Delaunay n21, RGG n2 21 and YouTube already have 48-start/four-method results; these five are excluded. E046 covers adaptive (p=3693), AS365 (2757), great-britain (3933), hugetrace-00000 (3030), hugetric-00000 (3414), hugetric-00010 (3632), liveJournal (2828), M6 (2647), NLR (2886) and rgg_n_2_22 (2897), all at p=ceil(sqrt(2(n+1))) with row-scaled int16 + positive float32 row scales and float64 accumulation. Ten graphs × 48 paired starts × four methods = 1,920 trajectories. 24 RAM-aware workers maximum; 1,000 attempts/100 s joint horizon and 100-patience/stable/certified stops. The expanded memory policy has an 80 GB RSS cap, 80% available-RAM budget, 8 GiB reserve, and requires at least 94.3 GB available RAM plus about 480.5 GB free disk before any EVA starts; no rank/precision fallback. Dedicated action-runner-maxkut / PCAG103A-15; isolated maxkcut-eva046 Conda environment and archive v2. Run #47389512631 passed hosted tests but the Windows live preflight rejected adaptive: estimated resident requirement 63,995,805,695 bytes versus a live budget of 46,755,731,865 bytes (58.44 GB available RAM); no EVA factorization started. Preserve E046 as the higher-memory full-rank variant for a machine with sufficient RAM; do not retry it on the current VM. No numerical results; no merge.**Experiment045 — memory-calibrated common-rank EVA factors (VM provisioning v2):** [protocol](notes/experiments/experiment045-memory-calibrated-eva.md). Five SNAP/DIMACS10 graphs; common rank 1,813 selected under a 40 GB process-RSS cap, 80% of measured available RAM, an 8 GiB protected system reserve, and aggregate disk requirements. Run #47367494567 completed and published all five factors (Amazon, DBLP, Delaunay n21, RGG n2 21, YouTube), each at rank 1,813; sweeps were 55, 55, 15, 15 and 25 respectively, with peak process RSS 5.03, 4.78, 30.85, 31.26 and 16.73 GB. None reached the angular tolerance before the time-target stopping condition. The workflow used the isolated maxkcut-eva045 Conda environment on action-runner-maxkut / PCAG103A-15 and preserved the persistent archive and manifests. Experiment044 remains on PCAG103A-13. No merge.

**Experiment044 — five-graph EVA rank comparison:** [protocol](notes/experiments/experiment044-rank-comparison.md). Rank 25 / recommended, 48 paired starts, four methods, later-of 1000 attempts and 100 s or stable/certified/100-stagnation convergence, resumable method prefixes, reuse only existing E041 and E043 factors; no new EVA solves; supersedes the three-arm run. PCAG103A-13 only, RAM-aware workers, explicit coverage and equal-prefix comparisons. Prospective; no merge.

**Experiment043 — recommended EVA rank:** [protocol](notes/experiments/experiment043-recommended-rank.md). Per-graph p=ceil(sqrt(2(n+1))), float64, 48 paired starts, 24 workers maximum, OR patience 100 / 10 s / 2000 attempts. Same PCAG103A-13 guard; E042 rank-1000 checkpoints preserved, active fixed-rank workload superseded by shared concurrency group. Resource guards prohibit rank substitution; subset reports explicitly mark missing graphs. Prospective; no merge.

**Experiment042 — rank-1000 SNAP/DIMACS10:** [protocol](notes/experiments/experiment042-rank1000.md). Fixed rank 1000, 48 paired seeds, up to 24 workers, first-hit patience 100 / elapsed 10 s / 2000 attempts; memory/disk guards, isolated archive, existing self-hosted Windows X64 labels plus an exact RUNNER_NAME guard required. E041 preserved. Some graphs exceed the observed VM RAM; no reduced-rank substitution or alternate machine. Prospective, no numerical results claimed; no merge.

**Experiment041 MATLAB v7.3 recovery (2026-12-03):** Run 47113646866 froze 11/15 EVA factors; four SNAP graphs failed before EVA because SciPy cannot read HDF5 MATLAB files. Added sparse v7.3 loading, targeted missing h5py wheel installation, synthetic format tests and exact legacy driver identity compatibility for the eleven completed factors. All other provenance and integrity checks retained; no numerical settings changed. See [incident/runbook](notes/experiments/experiment041-snap-rounding.md). New workflow verification pending; no merge.

**Experiment041 Conda recovery (2026-12-03):** Run 47025443991 failed before any factor invocation because `psutil` was missing. User authorized a targeted repair in existing `maxkcut` Conda. New single Windows `prepare-vm` job installs missing `psutil==7.2.2` only (no dependency upgrades), probes RAM/imports and runs existing kernel tests before the graph matrix. Archive, numerical identity and protocol remain unchanged; no merge. See [incident/runbook](notes/experiments/experiment041-snap-rounding.md). Windows verification pending.

**Experiment041 — prospective SNAP large-network rounding study:** [protocol](notes/experiments/experiment041-snap-rounding.md). 15 Table 3 instances, rank-25 EVA–Numba, 48 paired starts, GW/HS/CHS/KMeansNM only; no KL/ILS/refinement. Joint 300-patience / 100-second / 2000-attempt horizons, stable/certified exceptions. Up to 24 single-thread workers with RAM guard on PCAG103A-13, raw archive outside checkout. No results claimed until validated. Do not merge without authorization.

**Repository consolidation (2026-12-02):** Experiment025's historical remote result checkpoint tree (original branch head `6be7074331a79d36d8493230d23f7fc993816ba0`) is integrated alongside the newer compact full-study analyses in `main`. The remote `full/` subtree contains checkpoints for 32 graph directories and is not evidence of complete 71-graph raw publication; the full VM run and separate archive remain distinct. Both pilot and partial full trees are preserved byte-for-byte as Git objects; LFS content and signed-cut records have not been re-audited in this consolidation. The newer local-only execution mode is retained, together with the branch's bounded Git push confirmation, method-specific log staging, serial I/O guard and CI tests. Read [the interruption audit](notes/experiments/experiment025-full-windows-parallel-interruption.md) and [WinError recovery](notes/experiments/experiment025-winerror5-checkpoint-recovery.md). Historical runbooks and workflows refer to former experiment branches; do not recreate them or launch completed runs without explicit authorization. Existing VM-local worktrees and archives were not touched.

**Experiments039–040 — completed archived studies (consolidation 2026-12-02):** [E039 protocol](notes/experiments/experiment039-discrete-refinement.md) and [numerical appendix](results/gset/experiment039-discrete-refinement/full/Experiment039_Numerical_Appendix.pdf): 71 graphs, 30 paired starts, eight refinement arms, 52,320 outcomes including pilot controls. [E040 protocol](notes/experiments/experiment040-record-search.md) and [numerical appendix](results/gset/experiment040-record-search/full/Experiment040_Numerical_Appendix.pdf): eight-hour elite continuation, graph-equal mean archived-reference quality 99.54495% to 99.77071%, 47 graph improvements, 32 reference matches, two candidate exceedances (G35 and G37; not claims of new public records). Compact summaries, editable reports, storage manifests and source retained; raw checkpoints remain on PCAG103A-13. Original branch commits retained in merge history. Do not rerun completed numerics; prospective protocol status lines are historical records.

**Experiment038 — 100-second / 48-start extension:** 71 graphs × 48 paired starts × four methods = 13,632 trajectories; 24 single-thread graph workers on PCAG103A-13. Equal 100-second elapsed search budget (both clocks recorded); KMeansNM stops at stable assignments, any method at a certified global optimum, otherwise no patience or iteration cap. Existing fair-runtime-v2 results and manuscript frozen. Six serial 8-start shards, per-method start SHA checkpoints; final reports in refined/runtime/budget100s-48starts. Full scalar candidate traces and audited record partitions on durable VM archive, compact exact incumbent paths published with SHA manifests. No new EVA solves, no merge. Execution pending.
[Protocol](notes/experiments/experiment038-budget100s-48.md).

**Experiment038 technical manuscript:** short collaborative LaTeX contribution in [papers/hyperplane-sweep-experiment038](papers/hyperplane-sweep-experiment038/README.md). Uses completed fair-runtime-v2 results frozen at 64c6bc6, mathematical event scan, gain proof, pseudocode, complexity and matched elapsed-time comparison; CPU quantization documented. Explicitly credits Burer--Monteiro--Zhang rank-two angular rounding (Procedure-CUT, Section 4) and distinguishes repeated fixed-factor tangent searches. Abstract/introduction/author list reserved for collaborators. Earlier Experiment025 manuscript unchanged. Hosted compile only, no numerical rerun, no merge.

**Experiment038 — fair-runtime-v2:** original four runtime reports completed in run 46563221546 (commit ab63eb9), but KMeansNM's first centroid update was excluded, graph conversion was repeated inside HS/CHS, and Windows CPU time showed 15.625 ms observed granularity with 970 zero-time trajectories. User requested a fair comparison. New deterministic replays time both elapsed and process CPU from identical shared initial cuts; include the first and subsequent needed centroid updates, online Gaussian draws, and scoring/acceptance/stopping; precompute invariant edge/CSR arrays, remove unused CHS inertia diagnostics, warm all four on the actual graph, use 16 graph workers and single numerical threads. Preserve all cut/label/interval sequences and previous source; require exact archived-path audit. Publish the four requested runtime folders together only after all reports pass; historical reports remain available at ab63eb9. CPU quantization is retained and reported, not corrected by inventing timestamps. No new SDP, no merge. Execution pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 — four runtime comparisons:** Centroid Sweep completed/published in run 46548965648 (commit 4acbe596); original elapsed timing is perf_counter search seconds, not CPU seconds. User requests runtime/seconds-median, seconds-mean, cpu-median, cpu-mean. Archived elapsed traces are reused (artifacts 15445327589 and 15445622317); CPU-only deterministic replay on PCAG103A-13 measures cumulative worker process_time_ns, validates every candidate cut, packed label and interval count against SHA-verified original archives, stores per-start checkpoints outside checkout, uses 16 workers, one BLAS/Numba thread. No new EVA or changes to original results. Per-graph IQR or 2,000 paired start bootstrap draws; benchmark IQR of graph medians or 10,000 paired graph bootstrap draws; pointwise, not simultaneous. Actual clock quantization retained. Publication pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 — centroid sweep extension:** user requested E036 centroid-sweep as a fourth arm. 71 graphs × 30 matched E037 starts; frozen EVA, same Gaussian stream, patience 300 and cap 5,000. Exact E036 direction and fallback rules (first real proposal random because t=0 is nonaccepted); timing includes centroid calculation. New start-level SHA checkpoints on PCAG103A-13; independent original signed-edge score audit. Original three methods immutable. Four-method iteration and runtime PDFs, final median/best bars, patience tradeoff, paired graph-bootstrap comparisons, and separate CS trajectory folder; no merge. Numerical validation and publication pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 — time-based convergence:** median/runtime compact reports were published in `febdf0a`; previous raw trajectory export failed on a source manifest byte hash (repository checkout versus VM manifest). Recovery verifies the E037 committed manifest against the recorded SHA using only LF/CRLF variants, matches the VM file hash map, and retains every raw NPZ/JSON checksum and policy check. New runtime curves use observed cumulative post-initial search seconds, graph-equal mean and median, pointwise graph-bootstrap mean CI, and all 71 graph panels. No new optimization, same Experiment038; publication pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 report refinements:** original numerical run and 17-page mean/best-of-30 report complete; new median-first report with separate mean graph-bootstrap CIs, timing dashboard, and three 30-start trajectory folders are report-only. Hosted compact generation and read-only PCAG103A-13 export are separate jobs; no optimization, no new experiment number, no merge. See [protocol](notes/experiments/experiment038-patience300.md) and [report workflow](.github/workflows/experiment038-report-refinements.yml). Publication and visual verification pending.

**Experiment038 — prospective adaptive patience extension:** [protocol](notes/experiments/experiment038-patience300.md). Continue the 71 × 30 Experiment037 archived starts (no prefix cut recomputation), independent patience 300 for GW and sweep; natural stable-label stop for KMeansNM. Sensitivity 5–300, 5,000-attempt safety cap with explicit censoring, 16 graph workers on designated idle VM. Preserve raw extensions/checkpoints on VM, publish compact analyses and direct shared-axis dashboard PDF. No new EVA, no merge. Pending synthetic tests and full execution.

**Experiment037 — shared-axis comparison revision (2026-11-27):** Numerical data complete, 482,242 audited records. Earlier 96-page rendering passed in [46072554625](https://github.com/heri-espino/maxkcut/actions/runs/46072554625), publication failed on PDF xref whitespace. User now requests all three methods on the same dashboard. New 44-page report: 2 all-graph aggregates, 30 paired-start pages, 12 individual-graph panels covering all 71. Scoped binary Git attributes fix PDF whitespace checks; original data untouched. Reuse artifact 15229868946 on hosted runner only. New workflow publication pending; no merge without authorization. [Protocol](notes/experiments/experiment037-best-known-dashboards.md).

**Experiment037 dashboard recovery fix (2026-11-27):** hosted recovery [46069574170](https://github.com/heri-espino/maxkcut/actions/runs/46069574170) failed on PDF page 1 title bounds, not numerics. Fixed-size PDF canvas, explicit margins and a real-data preflight now precede all-page validation; diagnostic files retained on failure. Reuse compact artifact 15229868946 only, no VM or numerical rerun. New hosted run and publication remain to be verified. See [incident/protocol](notes/experiments/experiment037-best-known-dashboards.md).

# maxkcut

**Experiment037 — numerical computation complete; dashboard-only publication pending (2026-11-27):** [protocol](notes/experiments/experiment037-best-known-dashboards.md). [Run 46065620135](https://github.com/heri-espino/maxkcut/actions/runs/46065620135) passed synthetic tests, 71-graph computation and compact upload; LaTeX failed. User requested dashboards only: 90 individual + 6 aggregate pages in one direct PDF, individual figures and compact data; no LaTeX or separate numerical appendix for E037. Reuse artifact 15229868946 on hosted runner; never rerun compute or touch VM. Keep branch until publication verified; no merge without authorization.


**Experiment035 — prospective patience sensitivity:** [Protocol](notes/experiments/experiment035-patience-sensitivity.md). Recover audited E034 from run 45815246196; extend exact trajectories to joint patience 100, extract 5/10/20/50/100 policies, measure strict gains, failure hazards, geometry and time. No new EVA or repeated archived rounding. No merge without authorization. Results pending audit.

## Experiment032 — all-71 G-set Y versus -WY rounding COMPLETE

[Experiment032's reproducible protocol](notes/experiments/experiment032-all-gset-field-rounding.md) compares **GW and antipodal K-MeansNM** rounding of archived EVA vertex embeddings `Y` versus the negative signed local fields `-WY` across **all 71 G-set graphs**. It reuses **one historical SHA-verified EVA factor per graph**, and evaluates **50 common seeded Gaussian normals per graph** for both representations and both algorithms: 71 × 50 × 4 = **14,200 signed Max-Cut partitions**, with exact signed-edge re-scoring and every Lloyd best-so-far iteration. No EVA/SDP solves and no Flip/KL/ILS; all inputs and Experiment025 VM-only results remain immutable. [Driver](scripts/experiment032_all_gset_field_rounding.py), [synthetic tests](tests/test_experiment032_all_gset_field_rounding.py), [gated Windows workflow](.github/workflows/experiment032-all-gset-field-rounding.yml), and [isolated results](results/gset/experiment032-all-gset-field-rounding/). **COMPLETED AND VERIFIED:** [Actions run #44012539461](https://github.com/heri-espino/maxkcut/actions/runs/44012539461) passed hosted tests, Windows computation and independent hosted re-scoring of **all 14,200 original signed cuts**. GW's mean graph-equal effect was +0.000198%; K-MeansNM's was +0.023957% overall, +0.001531% on 35 positive-only graphs and +0.045759% on 36 signed graphs. **42 graphwise KM means improved, 3 tied and 26 worsened**. Signed planar/toroidal effects contrasted with signed random losses. [Completed 71-graph report](results/gset/experiment032-all-gset-field-rounding/report.md) · [71-row table](results/gset/experiment032-all-gset-field-rounding/per_graph.csv) · [two reproducible SVG figures](documents/presentations/assets/experiment032_km_relative_by_graph.svg) · [111-slide Marp source](documents/presentations/maxkcut_full_research_001_025.marp.md). No PR merge without explicit authorization.

## Experiment031 — Signed-edge geometry and matched GW hyperplanes

A [preregistered diagnostic experiment](notes/experiments/experiment031-signed-gw-geometry.md) studies how positive and negative graph-edge weights affect EVA embedding angles and Goemans–Williamson random-hyperplane classifications. It reuses **all 1,000 frozen EVA factors** from Experiments028/029 (five G-set graphs, 100 seeds, p=41 and p=800), uses **16 matched Gaussian hyperplanes per factor**, and records 16,000 Y versus -H and positive-edge-only projection comparisons, with **48,000 auditable original signed cuts**. Positive-only G1/G14 are controls; G6/G11/G18 include signed weights. The angular expected cut is computed exactly from each factor. There are **zero new EVA, SDP, clustering, KL or ILS solves**. [Driver](scripts/experiment031_signed_gw_geometry.py), [tests](tests/test_experiment031_signed_gw_geometry.py), and [one-shot hosted-gated runner workflow](.github/workflows/experiment031-signed-gw-geometry.yml) produce new results **only** under `results/gset/experiment031-signed-gw-geometry/`. **Completed and independently audited (2026-11-16):** all 1,000 source factor identities, 16,000 paired GW normals and **48,000 original signed feasible cuts** passed the separate hosted auditor. Signed-edge mean angles at p=41: G6 positive 106.39° versus negative 73.64°; G11 144.64° versus 35.69°; G18 120.27° versus 57.76°. GW labels from Y and -H differed for fewer than 0.01% of vertices, but the negative-edge-field ablation at fixed Y changed 11–16% on signed graphs. [Full scientific findings](notes/experiments/experiment031-signed-gw-geometry.md) · [results](results/gset/experiment031-signed-gw-geometry/report.md) · [positive/negative angle figure](results/gset/experiment031-signed-gw-geometry/signed_edge_angles.svg) · [negative-field ablation figure](results/gset/experiment031-signed-gw-geometry/gw_negative_field_ablation.svg) · [successful hosted independent audit](https://github.com/heri-espino/maxkcut/actions/runs/44006548472). The completed workflow is now manual-only; original EVA factors and all prior research are immutable. The study is independent of unmerged Experiment030 PR #87; do not merge without authorization.

## Experiment030 — Signed local-field clustering without rerunning EVA

A new [preregistered frozen-factor study](notes/experiments/experiment030-local-field-clustering.md) tests whether the local weighted field `H=WY`, its magnitude `||h_i||` or normalized coherence `||h_i|| / sum_j |w_ij|` improve antipodal spherical K-MeansNM on **the existing** 1,000 EVA factors (5 G-set graphs × 100 seeds × p=41 or p=800). Six controlled inputs, including normalized direction and weighted-degree baselines, produce **6,000 original signed Max-Cut scores**. [Driver](scripts/experiment030_local_field_rounding.py) · [synthetic checks](tests/test_experiment030_local_field_rounding.py) · [dedicated hosted-gated Windows Actions workflow](.github/workflows/experiment030-local-field-clustering.yml). All full iteration traces and packed labels are archived in `results/gset/experiment030-local-field-clustering/` with exact baseline-factor SHA references, without duplicating or modifying Experiment028–029 factors. **Completed and audited (2026-11-16):** all 6,000 original signed partitions, 1,000 exact Experiment029 baseline matches, and 104,242 clustering iterations were independently checked and archived. Raw -H improves average paired signed cut on G11/G18, but worsens G14; its equal-graph mean relative change is +0.0602% at p=41 and +0.0349% at p=800, with graph-specific effects and unadjusted intervals. [Scientific report](results/gset/experiment030-local-field-clustering/report.md) · [paired confidence intervals](results/gset/experiment030-local-field-clustering/per_graph_method.csv) · [deterministic chart](results/gset/experiment030-local-field-clustering/raw_field_relative_effects.svg) · [successful independent verification](https://github.com/heri-espino/maxkcut/actions/runs/43966589165). The original solver and completed Ex028/029 factors remain untouched; primary workflow is now manual-only.

## Experiment029 — 100 EVA seeds, antipodal K-MeansNM only

[Protocol and reproduction notes](notes/experiments/experiment029-eva-kmeansnm-100seed.md): five 800-node G-set graphs G1/G6/G11/G14/G18, comparing the default p=41 versus full p=800 over **100 EVA initialization seeds each**, followed by one K-MeansNM clustering per factor. Reuse Experiment028's 50 verified original seed factors rather than re-solving them; compute only 950 missing factors. All 1000 cuts are scored on original signed graph weights. Results and exact factor/partition archives stay in `results/gset/experiment029-eva-kmeansnm-100seed/`, with scoped Git LFS and SHA-256 checks. This research extension does **not** modify any completed Experiment025 results or the VM's active research checkout. **Completed and archived (2026-11-16):** all 1,000 factor cases and original signed cuts passed audit, with 500 paired rank comparisons. [Numeric report](results/gset/experiment029-eva-kmeansnm-100seed/report.md), [per-seed data](results/gset/experiment029-eva-kmeansnm-100seed/all_runs.csv), and [full LFS archive](results/gset/experiment029-eva-kmeansnm-100seed/runs/) are retained. Mean equal-graph relative change for p=800 was −0.0477%, with all five graphwise 95% paired intervals spanning zero; full rank took 11–14× more EVA time. [Archive verification](https://github.com/heri-espino/maxkcut/actions/runs/43814521921) uploaded 1,900 LFS-tracked binary paths. The [primary workflow](.github/workflows/experiment029-eva-kmeansnm-100seed.yml) is now manual-only and frozen studies were untouched.

## Experiment028: Does full-dimensional EVA improve spherical clustering?

A scoped [five-graph, five-seed, two-rank experiment](notes/experiments/experiment028-eva-fullrank-pilot.md) compares p=41 with p=n=800 for G1/G6/G11/G14/G18, followed by GW, K-Means2N and K-MeansNM on the *original signed Max-Cut objective*. The reproducible [driver](scripts/experiment028_fullrank_pilot.py) and [self-hosted workflow](.github/workflows/experiment028-fullrank-pilot.yml) write new, checkpointed results under `results/gset/experiment028-eva-fullrank-pilot/`, without changing historical factors or Experiment025. **Completed pilot (2026-11-16):** 50 internally converged EVA factor solves and 150 verified original signed cuts were archived. [Full report](results/gset/experiment028-eva-fullrank-pilot/report.md), [paired data](results/gset/experiment028-eva-fullrank-pilot/paired_differences.csv), [sweep/factor archive](results/gset/experiment028-eva-fullrank-pilot/runs/). Full p=800 produced almost identical continuous objectives at approximately 11–14 times the runtime; the equal-graph mean cut differences favored p=41 for GW (−0.4303%), K-Means2N (−0.2197%), and K-MeansNM (−0.1046%). This is an exploratory five-graph study, not a universal rank theorem. All original experiments are frozen.

## Research documents

[Browse presentations, the mathematical monograph, and research deliverables](documents/README.md).
The editable sources, figures, and verified PDFs live together under `documents/`;
engineering documentation stays in `docs/`, and raw experiments stay in
`notes/` and `results/`. The active hyperplane-sweep manuscript remains in
`papers/` until its open PR can be coordinated.

## EVA and Max-Cut SDP mathematical monograph

A [49-page, reproducible mathematical monograph](documents/monographs/eva-maxcut/EVA_MaxCut_Theory_and_Examples.pdf) develops the Max-Cut integer problem, convex SDP primal/dual, Gram and spectral factorization (including the limits of ordinary Cholesky), Goemans–Williamson rounding, low-rank geometry, EVA coordinate ascent, KKT conditions, dual certificates and convergence. Part II includes fully certified five-cycle and weighted six-vertex wheel examples, with a seeded EVA trajectory.

The [modular LaTeX entry point](documents/monographs/eva-maxcut/main.tex) imports 20 [concept files](documents/monographs/eva-maxcut/sections/); the [monograph README](documents/monographs/eva-maxcut/README.md) provides build/reproduction commands, and the [experiment001 archive](documents/monographs/eva-maxcut/experiments/experiment001/) retains calculations. This documentation does **not** rerun or modify the G-set EVA factors, Experiment025 refinements, or the university VM.


**Experiment025 computational sweep COMPLETE locally (2026-11-03):** The university Windows VM completed and rechecked **71 graphs × 18 methods × 16 paired GW starts = 20,448/20,448 seed results**, with **1,278/1,278 complete graph-method cells** and `all_complete=true`. Full iteration archives were saved **only on the VM**, not GitHub. **Independent cut rescore, off-VM backup, paired statistical analysis, and compact Git publication are still pending.** Do NOT repeat the EVA/SDP solve or the finished refinements. [See dated completion/provenance note](notes/experiments/experiment025-full-local-computation-2026-11-03.md) and [VM operations guide](docs/university-vm-experiment025-operations.md). Previous incomplete-progress notes in this README are historical.


**Experiment025 university VM handoff (2026-11-03):** Before issuing Windows commands or triggering self-hosted Actions, read [the current operations / exact paths / workflow decision runbook](docs/university-vm-experiment025-operations.md) and [the G44 local-only failure-and-recovery log](notes/experiments/experiment025-windows-local-recovery-2026-11-03.md). The user reported a restarted **local-only** 71-graph study; GitHub does not contain its live progress. Do not touch the active VM checkout, launch competing Actions numerical jobs, recompute EVA, or mistake the last user-observed 755/1,278 complete cells for a live measurement. Proposed storage-mode code: [PR #70](https://github.com/heri-espino/maxkcut/pull/70); backup complete raw archives separately before publishing compact summaries.


## Optional read-only geometry visualization

The previously isolated Experiment004 Streamlit dashboard is integrated as an
**optional** `maxkcut_viz` package. It reads saved EVA factors, archived
partitions, numerical traces, and locally existing convex Gram caches without
solving SDP/EVA or modifying experiment results. It is outside
`src/maxkcut/` to keep the Experiment025 optimizer SHA256 unchanged.

```powershell
python -m pip install -e ".[viz]"
powershell.exe -NoProfile -File .\scripts\launch_geometry_dashboard.ps1
```

Optionally install `.[viz,viz-umap]` for UMAP. See the
[geometry dashboard guide](docs/geometry-dashboard.md). If the VM is actively
writing Experiment025 results, open the visualization from a **separate main
worktree**, never by switching that running directory's branch.

## Branch maintenance

The active numerical archive is `experiment025-results`; `main` contains
integrated source, docs, and utilities. Historical merged PR branches are
removed only after exact-SHA verification and either ancestry verification or
publication of a SHA-verified archival Git tag, using the
[branch cleanup inventory](notes/maintenance/branch-cleanup-inventory.json)
and [audited cleanup script](scripts/maintenance/prune_merged_branches.py).
Closed **unmerged** experimental branches remain preserved; deleting a branch
is not permission to discard source, numeric archives, figures, or provenance.

**Experiment025 latest audit (2026-11-03):** [Run #41570037856](https://github.com/heri-espino/maxkcut/actions/runs/41570037856) succeeded on the university Windows 11 Conda runner for **54 pilot graph-method jobs, GW seed 1 only**. The full 71-graph/16-seed benchmark is **not complete**. Results live on experiment025-results with original signed-cut, per-iteration journals and strict-best partition files. [Detailed successful-run audit and direct 32-worker VM instructions](notes/experiments/experiment025-successful-pilot-parallel-vm.md). Full execution reuses frozen Experiment021 EVA factors; no new SDP solve.


Python research library for **Max-Cut** and **Max-$k$-Cut** using semidefinite relaxations, randomized rounding, and spherical $k$-means rounding.

The project is motivated by Ángel Eduardo Rodríguez Fernández's 2021 dissertation (Chapters 6–7). It is experimental research software: **solver success does not imply an exact optimum or a new approximation guarantee**.

**AI/research handoff:** Start with [RESEARCH_HANDOFF.md](RESEARCH_HANDOFF.md) for a concise chronology through the verified 71-graph Experiment021 dataset, numerical conclusions, open questions, and links to detailed archives. Follow [AGENTS.md](AGENTS.md) for binding implementation and reproducibility rules.


**Experiment025 execution release:** Use the [VM runbook](notes/experiments/experiment025-vm-runbook.md) and [PowerShell driver](scripts/experiment025-vm.ps1) for the full 71-graph study. It activates the existing maxkcut Conda interpreter, restores native library paths, checks 71 archived best-known feasible references, pins optimizer sources by SHA256, and uses scoped Git LFS for the massive iteration logs and binary partitions. A clean, dedicated experiment025-results branch is created from the validated main revision. The [Actions workflow](.github/workflows/experiment025-quality-first.yml) is now manual-only and operates on one method, avoiding the previous 18-method-per-graph six-hour timeout. The old queued Experiment025 run was cancelled; the GitHub Actions version remains subject to its per-job platform cap. Run the pilot before the full VM sweep; do not mix future optimizer code changes with existing results.

**Experiment025 Actions option:** The preferred GitHub Actions interface for the active dedicated Windows runner is [PCAG103A-13](notes/experiments/experiment025-actions-pcag103a13.md). The manual workflow targets the runner's actual `[self-hosted, Windows, X64]` labels and checks `RUNNER_NAME=PCAG103A-13` before optimization; no custom label is required. Launch the 54-job 3-graph pilot, then the six separately dispatched 213-job full batches (one after another), then final coverage. Each independent job resumes 16 GW-seeded full refinements, archives every best-so-far improvement, and pushes versioned outputs into experiment025-results. No new EVA solves. The direct VM script remains a fallback for any single method exceeding GitHub Actions limits.

**Preferred Experiment025 launch — seed-first:** The [seed-round runbook](notes/experiments/experiment025-seed-first.md) and [GitHub Actions workflow](.github/workflows/experiment025-seed-round.yml) let you select GW seed 1..16 for an entire G-set experimental round: 71 graphs × 18 methods, using the same GW direction per graph/method pair for that seed. Six internally chained 213-job matrices cover all methods; one user launch is required per seed, not per method batch. After each round, matched-prefix Max-Cut quality curves and topology-aware completeness are saved. The highest verified cut reached at any initializer, Flip, KL or ILS iteration is used, not the last iterate. No new EVA solves. The named runner has the default Windows/X64 labels; its identity is verified in the job. Run the three-family pilot before full seed 1.

**University Windows 11 runner note (2026-11-02):** Experiment025 Actions now uses the built-in Windows PowerShell (`shell: powershell`, executable `powershell.exe`) rather than PowerShell 7 (`pwsh`, unavailable on PCAG103A-13). The seed-round workflow performs a non-mutating Windows/Conda smoke test before scheduling its matrices; it finds the existing `maxkcut` Conda Python via `conda env list --json`, configured `MAXKCUT_CONDA_PREFIX`, or known env paths, with the correct native library PATH and `PYTHONPATH`. The prior run #41526784028 failed before starting numerical work due to `pwsh: command not found`. Cancel/replace old runs after the verified workflow fix; do not rerun the old commit.

## Experiment025 — Keep EVERY iteration and select the best-ever cut

[Experiment025 protocol](notes/experiments/experiment025-gw16-bestcut-quality.md) promotes **maximal feasible original signed Max-Cut found anywhere in the search**, not the last local-search iterate, to the primary objective. Every one of **16 common GW starts per method and graph** now undergoes its **own complete Flip / KL / ILS refinement** (not just the seed with the highest raw cut). The best cut from ANY initializer iteration, Flip sweep, KL pass, or ILS cycle wins.

A crash-recoverable [iteration journal](src/maxkcut/experiment025_journal.py) stores scores and diagnostics after each meaningful iteration and atomically saves the binary partition at every strict new best. Original signed graph cuts, graph/factor hashes, last ILS candidate and best-seen labels are separately verified. GitHub runner results are committed back to the experiment branch every **four completed seeds**, with 16-of-16 coverage required for the final method ranking. **Running time is not a ranking criterion**; unavoidable GitHub job timeouts are tracked as incomplete infrastructure constraints.

Implementation: [best-ever runner](src/maxkcut/experiment025_bestcut.py), [tests](tests/test_experiment025_bestcut.py), [Windows workflow](.github/workflows/experiment025-quality-first.yml). This is a separate experiment from Experiments023 and 024. Do not treat workflow launch or unit-test pass as completed numerical coverage.

## Experiment024 — 16 paired GW starts for every method

The [prospective Experiment024 protocol](notes/experiments/experiment024-paired-gw16.md) addresses an initialization-budget asymmetry: GW-screen16 screened 16 directions, while earlier K-MeansNM comparisons sometimes used one per restart. **Every one of the 18 method protocols now receives the exact same 16 Gaussian GW normals per graph**. Each method archives 16 signed raw cuts and raw partitions; the best initial candidate gets **one common Flip → KL → ILS refinement**. Method-specific preprocessing/evaluation costs remain unequal, so this is a *paired-start* comparison, not a proven equal-compute benchmark. GW-RR is primary; K-MeansNM secondary. The seven MST arms are explicitly **GW-anchored deterministic-tree hybrids** (no misleading 16 independent MST random restarts). Results and completeness are separate from ongoing Experiment023.

The new [implementation](src/maxkcut/experiment024_paired_gw16.py), [analysis](src/maxkcut/experiment024_analysis.py), [tests](tests/test_experiment024_paired_gw16.py) and [workflow](.github/workflows/experiment024-paired-gw16.yml) support a three-family pilot followed by a 71-graph sweep. Full planned coverage is **71 × 18 × 16 = 20,448 matched raw graph-method-seed cells**, but each graph-method only performs **one postselection refinement**. Incomplete rows are recorded explicitly.

## Experiment023 — 71-graph missing-method and topology benchmark

**Status: workflow staged; numeric completion must be verified.** An independent [Experiment023 protocol](notes/experiments/experiment023-all-method-topology.md) and [self-hosted Windows workflow](.github/workflows/experiment023-method-topology.yml) evaluate 18 method/refinement protocols (MST, EM/CEM/Gibbs, direct hyperplane, multi-group, cut-aware, Tabu control) on every canonical G-set graph using **frozen EVA factors** and a common Flip → KL → ILS final stage. GW randomized rounding (`gw-rr`, original `FJ_EVA`) is the **primary baseline**; K-MeansNM (`control-paired`) is secondary. Each new cut is additionally compared to the maximum archived feasible cut from Experiment021, G63's historical 26,917 and the 17 published toroidal references, with proven upper bounds distinguished from best-known values. The [71-graph reference baseline table](results/gset/experiment023-method-topology/reference_baselines.csv) is committed. Three-family pilot gates the 71-graph sweep. Each case has capped CPU time, hard timeouts, factor/graph SHA, four archived binary partitions and graph-level checkpoints. The final graph/topology report must explicitly mark incomplete graph-method cells. **Do not claim this experiment is complete before GitHub Actions results and the coverage table confirm it.**

## Experiment022 historical-method extension: GW, MST, EM, KL/ILS

The [historical-method audit](notes/experiments/experiment022-graph-structure-methods.md#extension-include-historical-gw-mst-em-cut-aware-and-multigroup-methods) broadens the structural study beyond nine centroid initializers **without claiming 71-graph results for algorithms run only on G63**.

- On **62** saved graph cases, compare **20-start raw** EVA GW/FJ, K-Means2N and antipodal K-MeansNM; antipodal K-MeansNM reaches/ties the best of three on **61/62** graphs. This result describes rounding **before** Flip/KL/ILS.
- On **G63 only**, audit saved MST/coarsening, soft EM/CEM/Gibbs, multigroup k-means, cut-aware K-means, and full KL/ILS pipelines. Existing G63 best **26,917** came from Experiment013; elite EM retains the same cut but never improves the input in the archived pilot.
- No comparable all-graph EM/MST data are available in the audited summaries. All historical source coverage, per-method stages, pilots and missing summaries are recorded explicitly.

[Archived historical CSV tables, figures and report](results/gset/experiment022-graph-structure-methods/) · [Reproducible generator](src/maxkcut/historical_structure_comparison.py) · [Figure script](scripts/plot_experiment022_historical.py).

To reproduce **without numerical optimization**: `python -m pytest tests/test_historical_structure_comparison.py -q`, then `python -m maxkcut.historical_structure_comparison` and `python scripts/plot_experiment022_historical.py`.

## Experiment022 — Which initializer works for which graph structure?

A **retrospective 71-graph analysis** stratifies the existing 31,950 Experiment021 results by the published G-set generator families: 30 random, 24 planar-family and 17 toroidal graphs. Best-of-50 winners differ by topology: sample-antipodal wins/ties on 10/30 random; GW screen-16 on 8/24 planar-family and 11/17 toroidal. However **three toroidal graphs tie across all nine methods**, GW screen-16 has 16 extra evaluations, and a leave-one-graph-out family-specific selector did **not** beat a global selector.

- [Full source-grounded research report with two scientific figures](notes/experiments/experiment022-graph-structure-methods.md)
- [Saved retrospective statistics and figures](results/gset/experiment022-graph-structure-methods/)
- Reproduce exact connectivity/degree/triangle/cycle features locally using `python -m maxkcut.graph_structure_methods` (read-only; requires the complete original `data/` files).
- Validate with `python -m pytest tests/test_graph_structure_methods.py -q`. No new EVA solves or optimization restarts are required.

**Scope:** categorical group differences are descriptive. This is not a causal conclusion or an equal-compute superiority result. The `planar` benchmark label means a generator family, not guaranteed mathematical planarity.

## Experiment021 — Complete 71-instance G-set (verified October 29, 2026)

**All 71 canonical G-set instances are now covered:** 31,950 individually archived and seeded searches (nine K-MeansNM initializations × 50 matched restarts × 71 graphs). The [successful self-hosted Windows run #40831249367](https://github.com/heri-espino/maxkcut/actions/runs/40831249367) used the original Experiment019/020 30,600 searches and added **only G60, G61, G62** (1,350 searches) after new hash-verified Numba EVA factors converged. The final coverage report has **zero missing factors and zero incomplete instances**.

The best new full-pipeline signed cuts were G60 **14,124**, G61 **5,721**, G62 **4,816**. Best-of-nine exceeds the original paired K-MeansNM best-of-50 on **58 of 71** graphs, but this portfolio comparison has **unequal compute budgets** and is not an approximation guarantee.

- [Full methodology, sources, statistical findings and next steps](notes/experiments/experiment021-complete-71-gset.md)
- [Consolidated 71-graph statistical outputs](results/gset/experiment021-complete-71-gset/statistics/)
- [Completion workflow](.github/workflows/experiment021-complete-gset.yml)

To verify all 31,950 recorded searches without rerunning optimization:

```powershell
python -m maxkcut.eva_full_gset_completion_cli aggregate
```


## G77 (14,000 vertices): safe full convex GPU SDP preflight

G77 is the second-largest checked-in G-set graph by vertex count
(G81 has 20,000). Because full 14k×14k GPU PSD projection
may exceed RTX 4080 SUPER 16GB VRAM and WDDM limits, test
**one iteration only**, with the original convex SDP, and
**skip the separate 14k×14k CPU rounding factorization**:

```powershell
python scripts/precision_psd_benchmark.py --graph G77 --backends gpu-admm32-adaptive --rho 1 --admm-iters 1 --admm-abs 1e-5 --admm-rel 1e-4 --log-every 1 --restarts 1 --skip-rounding --timeout-seconds 1200 --output-dir reports/gset/g77-gpu-full-psd-1iter --publish-dir results/gset/g77-gpu-full-psd-1iter --push
```

**This is a resource/feasibility probe only**, without a
converged SDP solution or cut score. Inspect the GPU memory
and solver log before attempting ten iterations or more.
See [Windows G77 full SDP preflight](docs/g77-full-convex-gpu-preflight-windows.md).

## Adaptive penalty for full convex GPU SDP (RTX 4080 SUPER)

A controlled G11 comparison now supports **fixed vs adaptive rho**
for GPU float32/float64 full-matrix PSD-projection ADMM, preserving
the original SDP and original fixed-rho baseline. Run in **Windows 11
PowerShell** (one line):

```powershell
git pull --ff-only origin main
python -m pytest -q
python scripts/precision_psd_benchmark.py --graph G11 --backends gpu-admm32 gpu-admm32-adaptive gpu-admm64 gpu-admm64-adaptive --rho 1 --admm-iters 3000 --admm-abs 1e-5 --admm-rel 1e-4 --rho-update-interval 25 --rho-balance-mu 10 --rho-scale 2 --rho-min 0.0625 --rho-max 16 --cpu-threads 8 --restarts 20 --timeout-seconds 1800 --output-dir reports/gset/g11-adaptive-rho-strict --publish-dir results/gset/g11-adaptive-rho-strict --push
```

Every rho change is recorded, with correctly rescaled scaled-dual
iterates. GitHub publishing runs after each backend; adaptive convergence
and numerical precision are **not guaranteed**. See
[the Windows adaptive rho runbook](docs/g11-adaptive-rho-gpu-admm.md).

## G11 RTX 4080 SUPER precision and GPU PSD projection benchmark

A reproducible small-graph study compares original **CPU SCS
float64**, alternative **CPU SDPA float64**, and experimental
**GPU full-rank convex SDP PSD-ADMM float32/float64**.
Independent CPU/GPU full eigenprojection benchmarks measure kernel
speed separately from complete SDP solve time.

```bash
python scripts/precision_psd_benchmark.py --graph G11 --cpu-threads 8 --restarts 20 --admm-iters 120 --eigh-repeats 3
git add results/gset/precision-psd-benchmark
git commit -m "results: compare G11 CPU SDPA SCS with GPU full SDP precision"
git push
```

Requires compatible CUDA-enabled PyTorch and optional
`sdpa-python`; `docs/g11-precision-gpu-psd-sdpa.md` has the
complete Conda setup and validation procedure. Solver residuals,
precision differences, and all random-rounding trials are saved to
GitHub-ready results. **GPU PSD-ADMM uses the same convex SDP but
is a different first-order algorithm from SCS/SDPA**; unconverged
iterations cannot be interpreted as an optimal solution.



```bash
git clone https://github.com/heri-espino/maxkcut.git
cd maxkcut
conda env create -f environment.yml
conda activate maxkcut
python -m pytest -q
```

`environment.yml` installs the package **editable** from `src/maxkcut/` and includes CVXPY, SCS, NumPy, SciPy, pytest, Sphinx, Furo and MyST. If the environment already exists, use `conda env update -f environment.yml --prune`. Pip fallback: `python -m pip install -e '.[dev]'`.

## Inspect graphs first (no SDP solve)

```bash
maxkcut --graphs G11 G1 G22 --inspect-only
# or python -m maxkcut --graphs G11 --inspect-only
```

## Run a single controlled experiment

```bash
maxkcut --graphs G11 --k 2 --restarts 10 --solver SCS \
  --eps 1e-3 --max-iters 3000 --output reports/gset/g11-k2.jsonl
```

**Windows PowerShell users:** Bash uses a trailing backslash to continue long commands, but PowerShell does not. Use the one-line command below, or a PowerShell backtick as the last character of each continued line:

```powershell
maxkcut --graphs G11 --k 2 --solver SCS --eps 1e-3 --max-iters 3000 --restarts 20 --seed 2026 --output reports/gset/g11-first.jsonl
```

See the [Windows PowerShell guide](docs/windows-powershell.md) for the complete run, caching, solver comparison and result inspection.

The default `--max-n 1000` guard prevents unexpectedly large runs. The legacy entry point `python scripts/gset_benchmark.py` still works once the environment is active. Expensive GitHub Actions experiments remain **manual-only**.

## Import the library

```python
from pathlib import Path
import numpy as np
from maxkcut import load_graph, edge_arrays, cut_weight

graph = load_graph(Path("G-Set/G11.mat"))
edges = edge_arrays(graph)
print(graph.shape, len(edges[0]))
print(cut_weight(edges, np.zeros(graph.shape[0], dtype=int)))
```

Core public API: `load_graph`, `edge_arrays`, `cut_weight`, `solve_sdp`, `factorize`, `round_fj`, `round_spherical_kmeans`, `benchmark`.

## Performance tuning and reproducible SDP caching

**Numerical PSD note:** SCS may return a small negative Gram eigenvalue at
a loose tolerance. The rounding factorization now records and clips *small*
negative eigenvalues with a warning; it still rejects large violations. This
does **not** certify an SDP bound. To insist on a fresh, more accurate solve,
use `--eps 1e-5 --max-iters 20000 --no-sdp-cache` (potentially slower).
See [Windows PowerShell troubleshooting](docs/windows-powershell.md).

The first G11 run saves an SDP Gram matrix in `reports/gset/sdp_cache/`.
Re-running with a different seed or restart count **reuses the same SDP**
when the graph file and solver settings are unchanged.

```bash
maxkcut --list-solvers
maxkcut --graphs G11 --k 2 --restarts 10 --output reports/gset/g11-first.jsonl
maxkcut --graphs G11 --k 2 --restarts 20 --seed 2027 --output reports/gset/g11-second.jsonl
# Separately benchmark SCS iterative KKT mode
maxkcut --graphs G11 --k 2 --scs-indirect --output reports/gset/g11-indirect.jsonl
```

See [the performance guide](docs/performance.md) for bottlenecks, cache safety,
timings, and the limitations of CVXPY/SCS.

## First pass across every G-set instance (no SDP)

The repository includes **71 canonical text graphs in `data/`**: G1–G67, G70, G72, G77 and G81. The older `G-Set/` contains 71 legacy MATLAB files. They are separate datasets until weighted-edge identity is verified. Our
current dense SDP formulation is not a practical first-pass solver for all
71 at once, so there is a separate, **sparse signed-weight local-search**
baseline with resumable, fully archived results:

```powershell
git pull origin main
python -m pip install -e .
python -m pytest -q
maxkcut-sweep --inspect-only
maxkcut-sweep --compare-inputs
maxkcut-sweep --max-graphs 2 --output-dir reports/gset/full-first-pass
maxkcut-sweep --output-dir reports/gset/full-first-pass
maxkcut-sweep --compare-only
```

Default: **5 random starts, at most 20 one-flip sweeps/start, a soft
60-second graph budget**, sequential execution, per-graph restart-safe output.
The second batch command verifies/skips intact cases from the first. Results
include `summary.csv`, per-trial JSONL, graph weights, every cut partition
and full archive manifests. This is **not** the CVXPY SDP/GW/K-Means experiment;
see [the full G-set sweep guide](docs/full-gset-sweep.md).

## Reusable experiment archives and published benchmark proofs

The default is **20 rounding restarts per method**, not 100. The JSONL file
records every cut and numerical diagnostic. Every completed graph/k case
now additionally saves a self-contained archive of the normalized signed
graph edges, **every vertex partition** (bit-packed for Max-Cut), the
input file SHA256, Git commit, Python/package versions, solver parameters
and summary statistics.

The SDP Gram matrix remains in the existing fingerprinted cache and is
stored **once**, not once per restart. Future runs can reuse that SDP
without re-solving; archived partitions can be rescored without any SDP.
The command prints its archive path. Verify it using:

```powershell
maxkcut --verify-archive "reports/gset/artifacts/YOUR-RUN-ID/G11-k2"
```

See [experiment archives](docs/experiment-archives.md) for structure and
validation, and [proven G-set reference values](docs/gset-reference-values.md).
Notably, G11=564 was proved optimal in 2026 by a matching feasible cut and
toroidal upper bound, whereas many other G-set cut values are only
best-known heuristic results.

## Safely attempt the convex SDP across all 71 G-set graphs

G11 is now **verified on identical canonical input**: full convex
CVXPY/SCS SDP + Ángel clustering best cut 546 (numerical solver
`optimal`), versus CUDA nonconvex low-rank best 536, and the published
G11 optimum 564. To *attempt* every eligible full convex SDP without
launching huge numerical matrices in one process, the new
`maxkcut-sdp-batch` command runs each graph in a separate **CPU**
subprocess with bounded runtime and verified resume. It does **not**
silently replace the full SDP with CUDA low-rank. It reports larger
instances as **skipped**, never as solved.

```powershell
git pull --ff-only origin main
python -m pip install -e .
python -m pytest -q
maxkcut-sdp-batch --dry-run
maxkcut-sdp-batch --max-n 1000 --seconds-per-graph 600 --total-seconds 3600 --cpu-threads 8 --restarts 20 --output-dir reports/gset/full-sdp-batch
```

To continue the **remaining unsolved SDP graphs with no artificial
wall-clock timeout**, keep the original archive directory, preserve
solver/seed/restart settings, and increase the n cap gradually:

```powershell
maxkcut-sdp-batch --max-n 2000 --allow-large --no-wall-limit --cpu-threads 8 --restarts 20 --output-dir reports/gset/full-sdp-batch
```

The first 30 successful SDP cases are independently verified then
skipped; only newly eligible graphs run. The current implementation
still has **SCS's numerical max iteration cap of 3000** and the
machine's physical RAM limit. Raising `--max-n` beyond 3000 requires
`--acknowledge-huge-risk`: a huge dense PSD cone may exhaust RAM even
if there is no time limit. See
[unlimited-time full-SDP continuation](docs/full-sdp-batch.md).

The same command resumes verified successes. If your CUDA JSONL is
append-only and contains multiple archived runs of the same graph,
the comparison deterministically selects the latest **complete and
independently verified** run per graph (not the highest-cut run).
The comparison CSV records `cuda_run_id`, `cuda_candidate_runs`
and `cuda_selection_policy`. To regenerate an interrupted post-batch
CSV comparison **without rerunning any SDP**, use:

```powershell
maxkcut-sdp-batch --compare-only --output-dir reports/gset/full-sdp-batch --cuda-results reports/gset/all71-cuda-baseline.jsonl
```

The same command resumes verified successes. If
`reports/gset/all71-cuda-baseline.jsonl` exists, the batch also writes
an archive-verified comparison `sdp-vs-cuda.csv`; it separately saves
`summary.csv`, cases, solver logs and full partitions. The 64 GB
Windows PC should **not** attempt all 20,000-vertex dense full SDPs
blindly. `--allow-large` is needed to raise n > 1000; n > 3000
requires an additional explicit `--acknowledge-huge-risk`. Neither
a wall timeout nor these flags guarantees protection from RAM exhaustion.
Read [the full SDP batch safety and comparison guide](docs/full-sdp-batch.md).

## G81 — 128 GB VM, original full SDP, GitHub checkpoints

For the final and largest canonical G-set graph (**G81, 20,000
vertices**), use the dedicated Python VM launcher on Windows or Linux
with the existing Conda environment:

```bash
python scripts/run_g81_vm.py --cpu-threads 16 --checkpoint-seconds 900
```

It executes the **original full convex CVXPY/SCS SDP**, with SCS
numerical progress logging. Every 15 minutes the launcher commits
and pushes a small G81-only checkpoint (RAM/CPU, latest available
iteration/residuals, sanitized logs) to
[results/gset/g81-128gb-vm](results/gset/g81-128gb-vm/).
After independent validation of a successful G81, it also publishes
all 60 original rounded partitions and methods' cut scores,
excluding the multi-GB SDP Gram matrix and local secret paths.

**Observed first G81 failure:** CVXPY compiled successfully, but
SCS sparse-direct AMD/QDLDL initialization failed before any solver
iterations. On Windows the alternative SCS indirect mode can be
attempted without replacing the original convex SDP:

```powershell
python scripts/run_g81_vm.py --scs-indirect --cpu-threads 16 --checkpoint-seconds 900
```

This writes to separate `reports/gset/g81-vm-128gb-indirect/`
and `results/gset/g81-128gb-vm-indirect/` folders rather than
overwriting failed evidence. **These are file/log checkpoints,
not saved SCS iteration state.**
An interrupted G81 solve must still restart numerical SCS from the
beginning; 128 GB RAM does not guarantee it fits/finishes.
See [the complete clean-VM setup, commands and limitations](docs/g81-128gb-vm.md).

## Publish full convex SDP results to GitHub for supervisors

The actual full SDP G-set experiments run locally and save results
under ignored `reports/`. **Your supervisor cannot see those files
until you explicitly publish them.** The separate publication command
creates small, privacy-conscious, independently archive-verified Git
snapshots in tracked `results/gset/full-sdp/` without launching any
SDP or CUDA calculation.

```powershell
maxkcut-sdp-publish --output-dir reports/gset/full-sdp-batch --push
```

For ongoing GitHub progress updates **while the solver runs in another
PowerShell window**, keep this second command active:

```powershell
maxkcut-sdp-publish --watch-seconds 900 --push --output-dir reports/gset/full-sdp-batch
```

Only a changed publication creates a new Git commit. The publisher
requires `main`, never force-pushes or runs `git pull`, and
does not upload raw dense SDP matrices, Windows paths, or logs.
The GitHub folder includes `README.md`, case statuses, per-method
statistics, all recorded rounding scores, solver provenance and a
graph-verified CUDA comparison when available. Full
[publication instructions](docs/full-sdp-publication.md).

## Monitor full convex SDP convergence

The read-only progress view can be run in a second PowerShell terminal
without stopping or restarting an existing CPU convex SDP batch:

```powershell
maxkcut-sdp-batch --status --output-dir reports/gset/full-sdp-batch
maxkcut-sdp-batch --watch-progress --output-dir reports/gset/full-sdp-batch
```

For future graph attempts, use `--solver-progress` in the same
`maxkcut-sdp-batch` solve command to save SCS verbose iteration,
primal/dual residual and duality-gap diagnostics to each
`runs/Gxx/attempt-NNN/solver.log`. A monitor cannot obtain numerical
progress retroactively from an already non-verbose G56 solve, and
an SCS iteration/max iteration count is **not a completion percentage**.
See [full SDP batch progress](docs/full-sdp-batch.md).

## Full convex SDP versus CUDA low-rank comparison

The original `maxkcut` command **already solves the full convex SDP**
with CVXPY/SCS. A new lightweight `maxkcut-sdp-compare` command compares
its archived G-set cut results against an existing `maxkcut-gpu` CUDA
low-rank run **only after verifying identical normalized weighted graph
snapshots**. It reports the three GW/K-Means methods separately, per-method
best and mean cuts, numerical SDP solver status, cache-independent
optimization durations, published G-set references and conditional proven
optimality gaps. Graphs with no successful full SDP remain `NOT_RUN`.

From **Windows PowerShell** in the repository root:

```powershell
git pull --ff-only origin main
python -m pip install -e .
maxkcut-sdp-compare --preflight-seven
maxkcut --graphs G11 --gset-dir data --k 2 --solver SCS --eps 1e-3 --max-iters 3000 --cpu-threads 8 --restarts 20 --seed 2026 --output reports/gset/g11-fullsdp.jsonl
maxkcut-sdp-compare --sdp reports/gset/g11-fullsdp.jsonl --cuda reports/gset/g11-cuda-strong.jsonl --output reports/gset/g11-sdp-vs-cuda.csv
```

The **seven graph instances omitted by the thesis** are
G55, G56, G60, G61, G70, G77, G81. The preflight command reports each
graph's n and single dense-Gram RAM **lower bound**. Do not blindly use
`--max-n 20000` with the full CVXPY SDP on a 64 GB RAM workstation:
semidefinite-cone eigenprojections and temporary allocations are much
larger than a single n-by-n matrix. CUDA low-rank cuts are **not** full
convex SDP solves. Read [the full SDP comparison protocol](docs/full-sdp-comparison.md).

## Native Windows CUDA low-rank Max-Cut (optional)

The original full SDP + GW/K-Means thesis experiment remains under
`maxkcut`. A separate `maxkcut-gpu` command uses **optional PyTorch CUDA**
for a *nonconvex rank-restricted vector Max-Cut optimization*, then feeds
its vectors into the same thesis-inspired GW/K-Means2N/K-MeansNM rounding
functions. This is a **different optimizer**, not a GPU port of the
full convex CVXPY/SCS SDP. It forms **no dense n-by-n Gram matrix**,
works with the original signed graph weights, and is supported only
for **k=2**. Its vector objective is **not** a certified SDP bound.

Your RTX 4500 Ada can use a precompiled Windows CUDA PyTorch wheel without
WSL, administrator privileges or the standalone `nvcc` compiler.
Keep your current Conda environment intact and install a separate GPU one:

```powershell
conda env create -f environment.yml -n maxkcut-cuda
conda activate maxkcut-cuda
python -m pip install "torch==2.13.0" --index-url https://download.pytorch.org/whl/cu132
python -m pytest -q
maxkcut-gpu --device-info
maxkcut-gpu --graphs G11 --device cuda --rank 32 --epochs 200 --optimizer-starts 2 --restarts 20 --seed 2026 --output reports/gset/g11-torch-cuda.jsonl
```

The default device is `cuda` and the program **refuses to run** if a
CUDA-enabled PyTorch installation is unavailable. `--device cpu` is
an explicit CPU testing option, not an automatic fallback.

To reuse the saved rank-r factors but try a new set of K-Means/GW
rounding seeds, pass the same optimization `--seed` and a different
`--rounding-seed`. All graph weights, vector factors, original
optimizer histories, exact cut scores, and partitions are archived.
Use `--max-n 20000` explicitly to try large canonical graphs such
as G81; `--graphs ALL` requires `--allow-all` to prevent accidental
large batches.

See [the CUDA setup, mathematics and reproducible benchmark guide](docs/cuda-lowrank.md).

## CPU threading and optional NVIDIA GPU

Your G11 SDP uses dense semidefinite-cone projections. The number of logical
processors does not imply SCS automatically uses them all. Check hardware
visibility and use a controlled BLAS thread limit:

```powershell
maxkcut --hardware-info
maxkcut --graphs G11 --k 2 --solver SCS --eps 1e-5 --max-iters 20000 --cpu-threads 8 --no-sdp-cache --restarts 20 --output reports/gset/g11-cpu8.jsonl
```

`--cpu-threads` affects recognized BLAS/LAPACK thread pools, **not** every
solver kernel, and may be slower with too many threads. A separate
`--scs-cudss` flag requests an optional **CUDA/cuDSS-enabled custom SCS build**
for compatible NVIDIA GPUs; standard Conda SCS does not guarantee this
backend. It is not an automatic GPU speedup, particularly for SDP cone
eigenprojections.

The same `--cpu-threads N` flag now also sets SDPA's native
`numThreads=N` option. This matters for Windows users who saw
`Memory Exhausted (bad_alloc)` despite 64 GB RAM: limiting native workers
may reduce resource demands but cannot guarantee a successful SDP solve.
See the [SDPA/Windows troubleshooting section](docs/windows-powershell.md).

See the [CPU/GPU performance guide](docs/gpu-cpu-performance.md) and
[Windows PowerShell guide](docs/windows-powershell.md).

## Documentation and agent instructions

```bash
sphinx-build -b html docs docs/_build/html -W --keep-going
```

Read `docs/_build/html/index.html` for the Sphinx/Furo site, or `docs/index.md` for source. For contributors and AI agents, **start with [AGENTS.md](AGENTS.md)** and the [agent guide](docs/agent-guide.md).

- [Source-grounded research background](notes/background/README.md) — SDP mathematics, Chapter 7, prior art and open questions.
- [G-set reproduction runbook](notes/experiments/gset-cvxpy-reproduction.md) — inputs, protocol and numerical limitations.
- [Package architecture](docs/architecture.md) and [API](docs/api.md).

The `G-Set/` files are associated with Chapter 6's Max-Cut benchmark, **not** the 300 A/B/C/D random graphs used in Chapter 7. No full G-set SDP computation is claimed by this packaging refactor.

### Canonical input and published G-set comparisons

Both `maxkcut` and `maxkcut-sweep` now read the canonical `data/G*.txt`
files by default. Preserve previous experiments by selecting
`--gset-dir G-Set` explicitly for the older MATLAB inputs.
The new text reader validates the header, one-based edges, weights,
vertex identifiers and duplicate undirected edges.

To inspect graph equivalence and the published comparisons **without running
an SDP**:

```powershell
maxkcut-sweep --compare-inputs
maxkcut-sweep --compare-only
Import-Csv reports/gset/full-first-pass/comparison.csv | Where-Object {$_.paper_cut -ne ''} | Format-Table graph,our_best_cut,paper_cut,paper_upper_bound,reference_status,assessment
```

The 2026 Glass–Feder paper covers **17 toroidal instances**; only rows with
matching paper cut and certified upper bound have a proven optimal cut.
A filename match alone does not guarantee the older MAT file is canonical.
See [the new data comparison guide](docs/canonical-data-comparison.md).

## EVA vector-relaxation reproduction (experiment002)

A separate research backend now reproduces the sequential greedy
**Efficient Vector Ascent (EVA)** method (Gonzalez-Torres et al., 2026).
Unlike the full convex CVXPY/SCS method, EVA directly optimizes an
`n x p` factor and is **nonconvex**; its numerical objective is not
an SDP certificate. The initial target is published G-set graphs and
our existing full-SDP results, with independent GW, K-Means2N and
K-MeansNM roundings applied to the saved EVA factor.

The `maxkcut-eva` command writes full factor checkpoints, objective
histories, every signed weighted cut partition and verified graph
snapshots into the tracked `results/gset/experiment002-eva/` directory.
See the [EVA reproduction runbook](docs/eva-reproduction.md) and
[experiment protocol](notes/experiments/experiment002-eva-reproduction.md).
The numerical G-set reproduction has **not yet been run**; repository
code and documentation do not establish a result.


## All-graph EVA vs full-SDP benchmark

The independent experiment002 branch now supports an explicitly bounded
`maxkcut-eva --graphs ALL --max-n 20000 --continue-on-error` run
over the 71 checked-in canonical G-set graphs. Each graph archives the
complete EVA factor, all 60 rounded cuts, sweep logs, and a resumable
status; a per-graph summary CSV compares it against any existing
archive-verified full convex SCS SDP result on an identical input SHA256.

See [the all-graph EVA command and setup](docs/eva-reproduction.md)
and [experiment design](notes/experiments/experiment002-eva-reproduction.md).
No all-graph EVA numerical results have been claimed or produced in the
authoring environment.


### Extend archived EVA factors without another optimization solve

After EVA completes a graph, use `maxkcut-eva-round` to add 80 more
roundings per original method (20 + 80 = 100 each) without changing the
EVA factor, restarting its optimizer, or overwriting any partition:

```powershell
python -m maxkcut.eva_rounding_cli --graphs G77 --start-restart 20 --restarts 80 --methods FJ_EVA K-Means2N_EVA K-MeansNM_EVA --push --push-branch experiment002-eva-factor-reproduction
```

Two new optional hybrid methods are `FJ-Flip_EVA` and
`K-MeansNM-Flip_EVA`, each followed by signed-edge one-vertex
local improvement. New results include immutable factor snapshots and
all partitions under `results/gset/experiment002-eva/rounding-extensions/`.
See [the runbook](docs/eva-reproduction.md).


### Experiment005: exact one-edge MST rounding (no PCA)

For each **saved EVA factor**, form the conceptual complete graph of
full-dimensional row vectors and compute an exact MST using L1, L2 or
L-infinity distances. Remove the single longest MST edge, yielding
**two components**; score the resulting binary partition on the original
weighted G-set graph. The implementation uses Numba Prim (O(n^2 p)
time, O(n p) memory), not a dense distance matrix or PCA projection.
Each metric is deterministic: there are no meaningful MST restarts.

    python -m maxkcut.eva_mst_cli --graphs G63 --metrics l1 l2 linf --max-n 10000 --source-dir results/gset/experiment003-eva-numba --output-dir results/gset/experiment005-eva-mst

See [experiment005 protocol](notes/experiments/experiment005-eva-mst.md).


Full 71-graph mode (saved factors only, no optimizer) searches the
Numba output first, then the original NumPy output:

    python -m maxkcut.eva_mst_cli --graphs ALL --metrics l1 l2 linf --max-n 20000 --source-dir results/gset/experiment003-eva-numba --fallback-source-dir results/gset/experiment002-eva --output-dir results/gset/experiment005-eva-mst --continue-on-error --push --push-branch experiment005-eva-mst-single-linkage


### Experiment006: is the largest MST edge the right one to cut?

The longest geometric MST edge is only one option. The new exact
`maxkcut-eva-mst-center` command can reuse the same saved original-space
MST and compare: **most balanced edge** (largest tree-edge betweenness),
**weighted tree-diameter midpoint edge**, and **edge with the largest
original G-set weighted Max-Cut**. The third is score-informed rather
than a geometric center. Each rule yields one deterministic two-group
partition; no PCA, optimizer reruns, or random restarts.

    python -m maxkcut.eva_mst_center_cli --graphs G63 --metrics l1 l2 linf --rules balanced diameter_center bestcut --max-n 10000 --source-dir results/gset/experiment003-eva-numba --output-dir results/gset/experiment005-eva-mst

See [experiment006 notes](notes/experiments/experiment006-eva-mst-central-edge.md).


### Experiment009: multiple longest MST edges plus signed Max-Cut refinement

Starting from the saved exact full-dimensional EVA MSTs, remove
`q=1,2,4,8,16,32,64,128` longest edges. This creates `q+1`
connected tree fragments, which are optimized into just **two** Max-Cut
labels by contracting the original signed G-set graph and running
sparse local improvement. Then refine the resulting binary assignment
with unrestricted **vertex flips** on the original graph. The previous
best coarse result is inherited at increasing `q`, so the best
component-level cut cannot decrease. Exact trees are reused, not
recomputed; there is no PCA or second EVA optimization.

    python -m maxkcut.eva_mst_multicut_cli --graphs G63 --metrics l1 l2 linf --q-values 1 2 4 8 16 32 64 128 --coarse-restarts 20 --vertex-sweeps 20 --mst-dir results/gset/experiment005-eva-mst --output-dir results/gset/experiment009-mst-multiedge

The G63 benchmark to beat is **26,682** from the observed 1,000-restart
K-MeansNM plus local search run. No MST multi-edge result is claimed yet.
See [experiment009 protocol](notes/experiments/experiment009-mst-multiedge.md).


### Experiment010: Concurrent KL-style and Tabu local Max-Cut optimization

Experiment010 reuses the **archived, independently verified** G63
`K-MeansNM-Flip_EVA` partitions (experiment008's 1,000 rounds, best
feasible cut **26,682**) and refines *identical paired starting
partitions* with two independent signed-weight sparse heuristics:

- **Generalized KL-style** locked gain-sequence search: move each vertex
  at most once per pass and retain the best positive cumulative prefix.
- **Tabu** best-admissible signed gain search: allows temporary negative
  moves with tabu tenure, aspiration, stagnation cutoff and best-so-far
  recovery.

These solvers run in **two Windows-safe worker processes** by default,
using compiled Numba O(n+m)-memory routines. No new EVA factor, SDP
solve, MST, PCA or randomized rounding is required. Each chunk saves
all improved partitions and independently verified original weighted
Max-Cut scores to resumable archives.

```powershell
python -m maxkcut.eva_escape_cli --graphs G63 --source-dir results/gset/experiment008-eva-rounding-flips --output-dir results/gset/experiment010-eva-kl-tabu --methods KL Tabu --top-starts 200 --workers 2 --kl-passes 30 --tabu-steps 40000 --tabu-tenure 25 --tabu-stagnation 8000 --benchmark 26682
```

Use `--top-starts 1000` to run the full archive, automatically skipping
verified already-completed chunks under the same settings.
See [Experiment010 protocol](notes/experiments/experiment010-kmeans-kl-tabu.md).


### Experiment011 — Intensive elite KL search toward G63 27,047

G63's verified feasible 26,682 K-MeansNM-Flip baseline improved to
**26,886** through experiment010's KL; the new **27,047** target is
161 above this result, not a certified optimum. Experiment011 starts
from the independently verified **KL output partitions**, not the
original EVA vectors. Three independent strategies run concurrently:
**ILS-KL** (variable Hamming perturbations), **EliteMix-KL**
(complement-aligned elite recombination), and **Tabu-KL** (adaptive
Tabu bursts followed by KL). A compiled indexed max-heap reduces
KL's per-pass selection work from O(n²) scans to O((n+m)log n).

```powershell
python -m maxkcut.eva_elite_cli --graphs G63 --methods ILS-KL EliteMix-KL --top-elites 24 --replicates 5 --cycles 80 --kl-passes 12 --workers 4 --target 27047 --source-dir results/gset/experiment010-eva-kl-tabu --output-dir results/gset/experiment011-elite-search
```

No EVA rerun, PCA, MST or new rounding. All per-cycle traces and
signed-weight verified final partitions are archived with resumable
per-chunk checkpoints. See [experiment011 notes](notes/experiments/experiment011-kl-elite-search.md).


### Experiment012: improve K-MeansNM rounding before KL

Instead of applying KL only to the original archived EVA K-MeansNM-Flip
partitions, this experiment improves the **rounding geometry first**:
reproduce each seeded antipodal spherical K-Means trajectory in the
**full, original EVA ambient space**, optimize the signed Max-Cut
threshold EXACTLY along each resulting direction, and explore
additional graph-cut-scored directions before running accelerated KL.
A paired control applies KL to the original saved K-MeansNM-Flip cut
with the same restart and original experiment010 KL seed schedule.
Every restart archives all four stages and original weighted graph
score verification. It reuses saved EVA factors and rounding archives:
no PCA, no EVA optimization, no MST.

```powershell
python -m maxkcut.eva_cutaware_kmeans_cli --graphs G63 --top-starts 40 --direction-trials 48 --kl-passes 30 --workers 4 --target 27047
```

The observed prior KL best for G63 is 26,886; **27,047 is an
experimental target, not a certified optimum**. See
[Experiment012 protocol](notes/experiments/experiment012-cut-aware-kmeans-kl.md).


### Experiment013 — grid search across complete EVA rounding/Max-Cut pipelines

Instead of comparing one K-Means tweak at a time, Experiment013
systematically evaluates **43 checked-in combinations** of the
ALREADY solved EVA factor (G63 original R^119) with GW/FJ, antipodal
and ordinary spherical K-Means, objective-aware exact threshold
rounding, signed greedy vertex flips, generalized Numba KL with
independent repeat seeds, and optional iterated KL basin hopping.
Every configuration runs on identical verified experiment008
starting restart IDs, archives the **Round / Flip / KL / Final**
binary partitions, independently rescored original signed graph cuts,
settings, timing, and SHA256 identity. A parallel Windows-safe
runner supports a 40-start pilot, automated top-8 promotion to 200
starts, and top-3 promotion to all 1,000 saved restarts with partial
chunk resume. The grid is editable in
[configs/experiment013-grid.json](configs/experiment013-grid.json).

```powershell
python -m maxkcut.eva_pipeline_grid_cli --graphs G63 --top-starts 40 --workers 4 --chunk-size 10 --target 27047
```

Observed G63 benchmark remains **26,886** (Experiment010 KL);
27,047 is a target, not a certificate of optimality. See the
[full protocol and promotion commands](notes/experiments/experiment013-eva-pipeline-grid.md).

### Experiment015: optimize the ROUNDING normal directly (exact + stochastic gradient)

Instead of further optimizing the EVA matrix or running K-Means,
Experiment015 keeps the original full-space EVA factor Y **frozen**
and directly optimizes the random-hyperplane rounding vector r
in the original signed weighted Max-Cut C(sign(Yr)).

Methods: **exact great-semicircle signed Max-Cut line sweeps**,
**antithetic Gaussian-smoothed stochastic gradient ascent (ES-SGA)**
on the actual hard cut, **signed-edge minibatch logistic soft-SGA**,
and hybrids that run an exact sweep after each SGA method. KL
postprocessing is a separate paired control. All begin from the SAME
saved original GW random-hyperplane seed schedule, but do NOT rerun
EVA or K-Means.

Mathematically, ES-SGA estimates the gradient of
F_h(r)=E[C(sign(Y(r+h eps)))] using
E[(C(r+h eps)-C(r-h eps))*eps]/(2h), followed by
Adam and unit-sphere projection. Soft-SGA uses a different,
differentiable independently Bernoulli-rounded surrogate.
Both retain and archive the highest ACTUAL original signed
Max-Cut found, not the surrogate value.

```powershell
python -m maxkcut.eva_direct_rounding_cli --graphs G63 --methods linesweep es-sga es-sga-sweep soft-sga soft-sga-sweep --restarts 10 --chunk-size 2 --workers 4 --sga-steps 100 --sga-population 8 --line-directions 40 --kl-passes 25 --target 27047
```

Every raw/optimized direction and raw/after-KL binary partition is
saved in SHA-verified, independently rescored and resumable archives.
Observed G63 best is 26,917, target is 27,047 (not a proof of optimality).
See [Experiment015 notes](notes/experiments/experiment015-direct-hyperplane-cut.md).

### Experiment016 — Soft EM + Bernoulli CEM/Gibbs for G63 signed Max-Cut

Reuse the original full 7000×119 EVA factor Y (NO reoptimization of
Y or K-means). Soft spherical EM alternates entropy-regularized
signed-graph **Bernoulli mean-field probabilities** with normalized
EVA centroids, annealing temperature and verifying that each update
improves the same fixed-temperature free energy.

Compare four complete pipelines from matched randomized mean-sphere
starts or independently verified high-quality Experiment013 cuts:
`em-kl`, `em-cem`, `em-gibbs`, `em-cem-kl`.
CEM repeatedly samples and complement-aligns Bernoulli partitions,
then updates elite probabilities; Gibbs anneals exact conditional
single-vertex flip probabilities on the ORIGINAL signed weighted graph.
Every candidate/best partition is evaluated with actual hard Max-Cut;
KL is an optional comparison, not the definition of success.

```powershell
python -m pytest tests/test_eva_soft_em_bernoulli.py -q
python -m maxkcut.eva_soft_em_bernoulli_cli --graphs G63 --initializations mean elite --episodes 4 --chunk-size 2 --workers 4 --em-stages 4 --em-iters 8 --cem-generations 10 --population 48 --gibbs-sweeps 40 --kl-passes 25 --target 27047
```

All Bernoulli probabilities, original-signed-cut binary partitions,
complete traces, original EVA checksum and archive verifications are
retained in Git-backed resumable results. Best prior user-reported G63
cut is 26,917; target 27,047 is not certified optimal.
See [experiment016 protocol](notes/experiments/experiment016-soft-em-bernoulli.md).

### Experiment017: cluster EVA into 4/6/8/10 groups, then EXACTLY merge to 2

The original EVA factor is frozen. Generalize K-MeansNM's antipodal
k=2 spherical centers to k/2 opposing center pairs (k even), and
perform ordinary independent-center Lloyd updates. After every
clustering iteration, contract the original signed G-set graph
into the current k spherical groups, then exactly rank ALL
2^(k-1) distinct two-way group assignments (including the
trivial cut) by original weighted Max-Cut.

At k=10 this checks 511 nontrivial group mergers per iteration,
without enumerating 2^7000 vertex cuts. The best top-N unique
coarse partitions over all iterations are each refined with the
existing compiled KL implementation. Compare **k=2,4,6,8,10**
under the SAME original Gaussian initialization seed convention.
k=2 with paired centers and top_merges=1 reproduces original
K-MeansNM binary rounding exactly before optional KL.

```powershell
python -m pytest tests/test_eva_multigroup_kmeans.py -q
python -m maxkcut.eva_multigroup_kmeans_cli --graphs G63 --ks 2 4 6 8 10 --inits paired --restarts 10 --chunk-size 2 --workers 4 --max-iter 60 --top-merges 3 --kl-passes 30 --target 27047
```

Every k-way grouping, binary merge mask, top candidate and
refined 2-way signed cut is saved in independently verified,
SHA-fingerprinted, resumable archives. The current user-observed
G63 best remains **26,917**, target **27,047** (not a
global-optimality certificate). See
[Experiment017 notes](notes/experiments/experiment017-multigroup-kmeans-coarsening.md).

### Experiment018 — test nine K-MeansNM centroid initializations

Building on Experiment017, keep the ORIGINAL G63 EVA matrix fixed
and compare nine two-center spherical K-Means initializations:
original Gaussian antipodal, independent Gaussian, sampled EVA
antipodal, two sampled EVA rows, farthest cosine pair, spherical
k-means++, mean-sphere tangent perturbation, principal-component
antipodal with noise, and best-of-16 Gaussian hyperplane screening
on the ORIGINAL signed Max-Cut graph.

All receive the same seeded restart count, Lloyd iterations and
generalized KL passes; the 16-screen method explicitly uses more
initial cut evaluations. Compare raw hard cuts, KL cuts and actual
wall-clock budgets. The runner reuses the original completed EVA
factor and archives independently verified binary partitions.

```powershell
python -m pytest tests/test_eva_kmeans_initializers.py tests/test_eva_multigroup_kmeans.py -q
python -m maxkcut.eva_kmeans_init_cli --graphs G63 --restarts 3 --chunk-size 1 --workers 3 --max-iter 60 --top-merges 2 --kl-passes 25
```

[Experiment018 protocol](notes/experiments/experiment018-kmeans-initializations.md).

### Experiment019 — nine KMeansNM initializers, full matched Flips+KL+ILS

The nine original Experiment018 two-spherical-centroid initialization
methods are now compared on **50 matched G63 restarts** with the
SAME original 7000x119 fixed EVA factor and original signed graph.

Each completes **100 Lloyd iterations max → 20 positive-gain flip
sweeps → 30 generalized KL passes → 80 cycles ILS-KL (8 inner
passes)**, using the exact same postprocessing RNG seed schedule
as the original Experiment013 26,917 record. Saved best original
graph binary cuts are re-verified after each stage, archived
with complete trajectories and resumable fingerprints, and
ranked by best/mean/median cut and CPU time.

Windows runner `PCAG103A-13`:
`.github/workflows/experiment019-self-hosted.yml`.

```powershell
python -m pytest tests/test_eva_kmeans_init_full.py -q
python -m maxkcut.eva_kmeans_init_full_cli --graphs G63 --restarts 50 --chunk-size 5 --workers 4 --kmeans-iters 100 --flip-sweeps 20 --kl-passes 30 --ils-cycles 80 --ils-kl-passes 8 --kick-sizes 8 16 32 64 --temperature 12 --target 27047
```

[Full Experiment019 protocol](notes/experiments/experiment019-kmeans-init-full-pipeline.md).


## Hyperplane Sweep interactive educational companion

See [the mathematical explainer and static dashboard guide](docs/hyperplane-sweep-dashboard.md). Archive the educational PDF, LaTeX source, Python figure generator and figures in `documents/hyperplane-sweep/`; keep the interactive Pages dashboard in `dashboard/` and the manuscript in `papers/hyperplane-sweep/`. The original PDF/source archive has not yet been committed; do not claim it is published. The Pages workflow is hosted-only; no numerical computations are required.

## Historical Experiment027 integration notes (November 2026)

**New modular seven-method Max-Cut LaTeX research manuscript (10 November 2026):** [Main paper and build guide](papers/seven-rounding-methods/README.md) with [main.tex](papers/seven-rounding-methods/main.tex), seven deep implementation-grounded chapters for the top reported final best-of-16 protocols (Hyperplane Sweep, Angular Gain/Margin/Pair, paired K-Means, EM–Gibbs and cut-aware K-Means), TikZ figures, mathematical derivations, findings and original-source data checks. Separate draft PR #82 on dedicated paper branch (stacked on the E027 draft PR #80); no EVA/SDP/rounding reruns. PDF only, no PowerPoint; no PR merge without authorization. E025/E027 data provenance and inferential limits are stated in the paper.

**Detailed algorithm appendix in the full Marp presentation (9 November 2026):** [137-slide Experiments001–027 source](presentations/maxkcut_full_research_001_027.marp.md), now with 20 new Appendix A slides explaining and decoding all **9 Experiment021 initializer names, 18 Experiment025 protocols, 3 Experiment027 angular methods, five historical raw-EVA names**, and the Flip/KL/ILS/Tabu stages. Verified against actual source method tuples in [Marp verifier](presentations/verify_experiment027_presentation.mjs). Exports PDF and HTML only, never PPTX. Original 97-slide deck preserved.

**Proposed Experiment028 (research note only; no runs yet):** [Geometric landscape of hyperplane rounding without Flip, KL, ILS or any partition correction](notes/experiments/experiment028-hyperplane-geometry-proposal.md). Reuse saved EVA/GW factors and the repository's exact threshold and semicircle sweeps; study affine rotation/translation, rank, and signed graph structure with raw cuts, not final-refined scores. No SDP or experiment has been rerun. Current full Marp outputs: **PDF/HTML only (no PowerPoint)**.

**Presentation export choice:** The Experiments001–027 Marp deck now builds **PDF and standalone HTML only**, not PPTX; source Markdown and SVG figures remain in Git. The PDF/HTML-only [hosted workflow](.github/workflows/experiment027-marp-presentation.yml) supersedes the earlier PPTX artifact.

**Updated full Marp presentation (Experiments001–027, 8 November 2026):** [137-slide merged source](presentations/maxkcut_full_research_001_027.marp.md) with the complete previous 001–025 research story plus 20 Experiment027 research slides and 20 method-name appendix slides and **13 reproducible original-data SVG figures**; [provenance and build/export guide](presentations/EXPERIMENT027_PRESENTATION.md), [hosted PDF/HTML workflow](.github/workflows/experiment027-marp-presentation.yml). The old 001–025 deck remains unchanged. New charts read SHA-verified Experiment027 71-graph data; no EVA/SDP or historic numerical methods rerun.

**EXPERIMENT027 FULL RESULTS PUBLISHED AND VERIFIED IN GITHUB INDEX (2026-11-08):** [GitHub Release 71-graph raw data](https://github.com/heri-espino/maxkcut/releases/tag/experiment027-data-71g-2b313a624780291eb4dd), `published/experiment027/latest_release.json`, 71 per-graph SHA-identified ZIP entries containing **109,159** preserved original files and approx 149 MB compressed, and [new research-results handoff](notes/experiments/experiment027-published-71-graph-results-2026-11-08.md). GitHub-hosted independent audit report confirms **71 graphs, 3,408 new seed results + 2,272 historical GW/Hyperplane Sweep comparator seed archives**; three methods each start from 16 matched GW normals. Mean equal-graph best-of-16 gain vs *refined* GW: angular-gain +0.3167%, margin +0.3027%, pair +0.2814%, but **none demonstrates superiority over historical Hyperplane Sweep** (gain 30 win / 10 tie / 31 loss; mean Δcut −0.31). Best-of-three *post-hoc* angular portfolio beats HP 42 graphs, ties 13, loses 16, but uses extra methods/search budget; do not claim equal-cost improvement. Original Experiment025 raw all-18-method histories remain VM-local and not covered by the new release. The uploader reported GitHub server SHA checking; independently download-check Release ZIPs before claiming full off-VM readback. **Never repeat EVA, old/refined experiments or edit frozen optimizer. PR #80 is draft; no merge without authorization.**

**Experiment027 publishing without Git LFS (recommended, Nov 7 2026):** The Windows VM holds completed numerical archives that have not yet been verified uploaded. Use `scripts/experiment027_publish_release.py` to perform independent signed-cut audit and publish **full per-step raw results** as SHA256-verified GitHub Release ZIP assets, with small leaderboard, per-seed CSVs, manifests, and a stable `published/experiment027/latest_release.json` in ordinary Git. For pilot: `python scripts/experiment027_publish_release.py --graphs G1 G11 G14`; for complete 71 graphs: `--graphs ALL`. See [no-LFS publication runbook](docs/experiment027-release-no-lfs.md). Does not recompute EVA or historical methods. Use this instead of prior LFS commands if quota is unavailable.

**Publish Experiment027 data directly from the Windows VM:** `scripts/experiment027_publish.py` performs the full independent archive audit, exports checksum-verified immutable raw iteration archives via Git LFS and publishes readable analysis CSV/JSON under `published/experiment027/`. On the idle Experiment027 worktree, use `python scripts/experiment027_publish.py --graphs G1 G11 G14 --push` for pilot or `--graphs ALL --push` after full coverage. The publishing code alone does not upload VM results; see [publication and verification runbook](docs/experiment027-publication.md). Historical Experiment025 remains read-only.

**Experiment027 post-run analysis:** User reports successful numerical execution (scope not independently verified). New `scripts/experiment027_analyze.py` audits all archived new and historical 16-seed partitions and signed cuts, compares the three angular-guided methods against Experiment025 GW and Hyperplane Sweep, and saves a reproducible leaderboard/paired analysis. Run `--graphs G1 G11 G14` for pilot or `--graphs ALL` for the complete study; see [VM handoff and exact paths](docs/experiment027-vm-handoff.md). This read-only step performs no EVA or optimization.

**Current Experiment027 status (Nov 5, 2026):** User reports the corrected three-graph full pilot (G1/G11/G14; three new angular methods, 16 original GW starts per method) succeeded on the university VM. Independent verification of 9/9 completed cells, numerical results and off-VM backup is still pending. For the **two worktrees, immutable Experiment025 baseline, per-graph EVA-factor source resolution, new results/journal paths, SHA checks, and resumable Windows commands**, read **[Experiment027 VM handoff](docs/experiment027-vm-handoff.md)** and [Experiment027 scientific protocol](notes/experiments/experiment027-angular-greedy.md). Do not rerun EVA, any Experiment025 method or overwrite historical raw output. Correct launcher: `scripts/experiment027_from_archives.py`. The original factor directory assumption was invalid for G14.






The older `presentations/` directory is intentionally retained as a frozen compatibility snapshot for the Experiment027 slide verifier; newer decks remain under `documents/presentations/`. The historical Experiment028 geometric proposal is not the later numbered Experiment028 rank study. Later verified status takes precedence over historical pilot notes.
