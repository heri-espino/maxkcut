**Author revision (2026-12-16):** Figure 1 G-set xlim=[1e-5,10] s; Figure 2 SNAP xlim=[0.1,1000] s. Major decade ticks only; unchanged y limits, external legends and original exact post-step trajectories. Both display windows end within archived horizons; no dashed extrapolated tails or synthetic initial anchors needed. SNAP left boundary includes earlier completed work. Supersedes previous common-window instructions. Methodology and captions explicitly describe cohort-specific crops; no timestamp shifts, rounding/EVA reruns or changes to Holm/Wilcoxon results. Direct main update and compilation authorized by author. Prior verified compiled paper preserved at f64f5ffb815674ab46b6c182a57b55de813c4f2b.

**E060 follow-up (completed):** [Verified timing results](https://github.com/heri-espino/maxkcut/tree/f9ee19d0947a07ba13543b0bec4d7d770af6b7ef/results/experiment060-rounding-timing/run-49665149237-1). On Amazon, original / preflight-excluded / real-graph-warm first-round medians were 28.103 / 28.706 / 29.797 ms (GW), 130.907 / 128.662 / 134.635 ms (HS); original scan approximately 1 ms. All 12 ten-round prefixes exactly reproduced historical cuts. Neither tested overhead accounts for the orders-of-magnitude difference on this instance; graph size, computation, implementation and reporting differences remain plausible. One graph, two methods and two repeats per condition do not establish a universal cause. Author approved keeping measured timestamps and common positive-log [1e-5,1e3] seconds; paper now explains early G-set onset, longer SNAP trajectories, zero-time incumbent retention, display limits and dashed G-set retention. No full rerun or merge.

**Open timing discrepancy (documentation only):** [G-set/SNAP rounding onset audit](notes/experiments/rounding-timing-onset-open-issue.md). Both clocks originate at the initialized incumbent, but visible median improvements begin at very different times. SNAP includes a graph-wide certification scan inside the timer and uses different warm-up/reporting grids. Graph size may also matter; cause not isolated. Preserve timestamps and results, do not claim controlled speedups or launch new measurements until authorized.

**Remaining branch consolidation (2026-12-15):** [Preservation manifest and status](notes/archive/branch-consolidation-2026-12-15/README.md). Latest harmonized ASC manuscript and E058 results remain canonical. E038 fresh-EVA PHS96 full archive, E054/E055 exact-rounding evidence and additional E052 partial results are retained; E056 is a nonterminal snapshot, E057 was cancelled. Historical workflows and alternative manuscripts are inert. All audited source tips are retained in merge ancestry; do not restart old runs automatically. No new optimization or branch deletion.

**Reference URL availability:** the upstream Quicopt and OpenIsing historical commit URLs recorded in the older documentation returned 404 on verification. The bibliography links to verified accessible upstream revisions 74e97fd46b0864a0d7f5bfa107ee9f13bf850dad and 8be362e01208ad8d484dd009e80c07550385e664 (each contains 71 G-set entries). They identify the source collections, not exact historical row versions. The original 5 November snapshot and nine toroidal overrides are the authoritative numerical provenance; no denominator changed. The reference audit passed in run 49209571055.

**Median percentile fans and reference normalization:** median convergence plots now show central empirical 50/70/80/90% bands (tails 25/15/10/5%), fixed display y=[84,100], preserving the original IQR and all numeric data. `median_dispersion.py` calculates and reconciles the IQR from archived 71 graphwise medians and saves new NPZs; no optimization reruns. Exact 71 denominators in `supplementary/gset-reference-values.csv` derived from the original 2026-11-05 Quicopt/OpenIsing snapshot at 082aa6f7c0db6e09329ff7c4197918b9d9532ef3 and nine Glass–Feder 2026 toroidal reference overrides (G62 4870→4872). `verify_reference_normalization.py` checks every policy row and all 12,780 patience-300 trajectories. Cite original sources and exact table in Sections 10 and 14; 100% is the frozen reference, not universally OPT. Auxiliary historical fan workflow now manual-only with pinned AwesomeFigures dependency, to avoid racing manuscript publication. Prior PDF preserved at cac84db3df5e59084b8cf9c1dea726748062541d.

**Latest visual style:** use authors' AwesomeFigures palette (hues 79/204/319/144/19/264, contrast ratio 1.4, start luminance .66, chroma .35, alpha .8, white background and preserve_apparent), pinned to package commit d673decd59132094d0763c9e22d4fd6098ff6def. Method order GW, KMeansNM, HS, CHS, PHS32, PHS96. Curves solid, no markers; retain exact step geometry and original 25/50/75/95 fan and IQR. Pairplot winner colors match histograms; equality line solid, ties gray, full 600-dpi raster retained. Keep heatmap diverging and manuscript STIX typography. Restyle active figures using `restyle_manuscript_figures.py` from archived arrays; preserve original fan alternatives and historical numerical reports. Paper-specific 10M figure derived from frozen matched curves and paired contrasts. Validate input hashes, all figures in Section 11 and SNAP link. No new optimization. Prior manuscript at 14cdbba4b15c64750106831e8c71e61d4e7a3e51.

**Full-matrix publication repair:** workflow 49197083232 produced a 24-page PDF (2700227 bytes), and pdfimages verified the complete pairplot on physical page 15 at 931 x 931 effective DPI. The run failed only on brittle extraction of the heatmap caption. Recover the exact compiled artifact 16710986197, verify unchanged source files, use the heatmap's embedded axis labels and pairplot's embedded image to establish placement, preserve all numerical/hash and SNAP hyperlink checks, render both actual pages, and publish. Subsequent builds compile normally. No new scientific changes. Source 17aa3fbe807a8a8f9e8ee221a436783d11b828e2.

**Latest terminal visualization selection:** two separate figures within Section 11.1, not a dashboard. Full 6x6 heatmap (36 entries, zero diagonal) and full 6x6 pairplot (30 ordered scatter panels and six marginal histograms). Each graph point uses the winning method's histogram color; ties gray; mirrored W/T/L checked. Pairplot is fully rasterized at 600 DPI, with lossless PNG embedded in LaTeX and standalone raster PDF. CI checks PNG hash, image dimensions and effective DPI using pdfimages, plus actual placement of seven figures and the preserved SNAP hyperlink. Prior compiled version preserved at f2f8945e346583491ef59ce8ac6cfe26a12b07f2. Retire old side-by-side recovery/coordinate assertions. PR #124 concerns independent SNAP report work and is not modified. No new optimization or numerical changes.

**Publication repair for side-by-side dashboard:** run 49195206358 compiled the exact 23-page PDF (916523 bytes) and validated the numerical data and SNAP hyperlink, but Poppler's `-bbox` output contained an invalid XML character. Replaced strict XML parsing with tolerant HTMLParser word coordinates; verify left/right labels and top-aligned panel headings, and retain all subsection and source-hash checks. Recover the compiled artifact from that exact run (16709724527), after checking that manuscript sources and figures have not changed. Render the actual dashboard page and publish the PDF with placement receipt. Normal later builds compile from source. No changes to the scientific text or figures. Source commit c401151464270406d23ca098f29dc028629aea3f.

**Compact terminal dashboard and SNAP citation:** Figure 1 now places its upper-triangular heatmap and lower-triangular graphwise pairplot in a single horizontal row (37% and 61% of full text width, respectively), using a normal CAS top/page float and preserving subsection boundaries. Plot labels are enlarged moderately for print legibility. All data and statistics remain unchanged. Section 12 and data availability cite the frozen, incomplete `results/snap/SNAP_Partial_Report.pdf` at commit 532550ed034d308ebda30ca0413fd8290500ac64; SNAP is not pooled with G-set. CI checks the new hyperlink and actual left/right plot coordinates, as well as results-section placement. No optimizer rerun. Previous compiled manuscript preserved at 532550ed034d308ebda30ca0413fd8290500ac64.

**Results float placement:** use CAS `pos=!tp` for ordinary full-width results floats, `pos=p` for the large combined dashboard, and explicit subsection-end `\\clearpage` boundaries so no figure/table can move past its own results subsection. Flush all remaining results floats before Discussion. Use the lastpage package for the footer rather than CAS's premature last-page estimate. CI verifies actual physical PDF pages for every figure against subsection headings and publishes a placement receipt; the one-time artifact-recovery path has been retired. No scientific, numerical or figure content changed. The prior compiled PDF is preserved at c9c5896d25eca088249ff3c009eb4a66d8157463.

**Dashboard publication repair:** run 49192673993 compiled 20 pages (913279 bytes) and LaTeX logs show both embedded figures on page 17. Publication failed only on brittle panel-heading extraction. Recovery restores the exact artifact (16709037784) after source-diff verification, checks actual embedded plot labels and graphwise W/T/L annotations on the same page, checks source hashes, renders the dashboard page, and publishes. Subsequent builds use normal LaTeX compilation and the corrected validation. No manuscript or numerical changes in this repair. The exact failed-build source is e54e2bd9ead3689b88e9f91eedcc6f4ac65693ec.

**Combined terminal dashboard:** Section 11 includes the strict upper-triangular heatmap (15 visible contrasts, diagonal and lower triangle masked) and graphwise pairplot together in one full-width, height-constrained figure; Table 2 remains unchanged. Both panels use the same archived data, and the script checks all 15 means and W/T/L counts. CI verifies that both panel titles occur on the same PDF page. Separate vector/PNG assets remain available. No numerical changes or optimizer reruns. Prior full heatmap and separate supplementary plot preserved at a53550a2d61c4f47077e8e7339d7c5f155eda11f.

**Terminal paired visualizations:** Table 2 retains all 15 numerical contrasts. The main paper adds `figures/six-paired-terminal-heatmap.pdf` (column minus row, pp), and links `figures/six-terminal-pairplot.pdf` (15 graphwise scatter panels, 71 observations each, diagonal histograms, W/T/L). Both are generated from archived terminal graph means and validated against Table 2 differences and counts by `python papers/applied-soft-computing/plot_terminal_pairwise.py`. CI publishes both PDF/PNG figures, graphwise CSV, matrix CSV and provenance receipt alongside the compiled two-column PDF. Existing figures and numerical archives unchanged. No optimizer rerun.

**Unified benchmark narrative:** report one completed paired six-method G-set benchmark (71 graphs × 30 starts × six methods = 12,780 trajectories), not the historical four/five-method chronology. Verified `generated/provenance.json` lists PCAG103A-15 and 32 Numba threads for all 71 graphs; the fresh-EVA source driver uses 300-round patience, 5,000-round cap and stable-label stopping for KMeansNM. Removed hardware and clock counts belonging only to the old replay, and moved obsolete SNAP/DIMACS10 planned protocol out of the manuscript. The 10M subset is a complementary extended-budget analysis with different stopping and coverage, explicitly not pooled. No numerical or figure changes. Previous methodology and manuscript preserved at `0a9ed8a1b22e3bae92349685ec9e9dbb791aa125`; all historical archives remain intact. CI checks the unified text and five supplementary report links.

**Six-method bibliography and build repair:** run 49170307023 generated a 20-page PDF but failed the stale post-build assertion for `IQR across graphwise medians`; the revised wording is `interquartile range across graphwise medians`. Corrected the assertion, and check the actual five PDF hyperlink destinations with `pdfinfo -url`. Replaced superseded four-method dashboard citations with the five verified reports in `results/gset/experiment038-patience300/full/refined/six-methods/`, pinned to commit `5c6f439b6faa67ebf3e43565657e854edf26ef37` (all 71 graphs, 30 paired starts, 12,780 trajectories). Section 11 and data availability cite them; historical source archive remains distinct. Fixed numeric-style author citation warning in Section 12. No figure or numerical changes.

**Section 11 editorial revision:** Four scientific subsections (terminal quality; common evaluations; computational resources; extended budgets) replace nine draft subsections. All six numerical tables and five core figures are retained. Former pairwise heatmap, per-graph bar plot and terminal quality–cost plot are supplementary; original full section is retained in `supplementary/section11-extended-results.tex` (not compiled). Instance-specific bound moved to Section 12; Section 10 clarifies nested bootstrap quantiles. Frozen numerical data, selected mean fan chart and median IQR unchanged. No new optimization. Previous complete PDF and source preserved at `85f44de9f064ae4247b7ea6a0601170d1cd84e5a`.

**Selected fan-chart configuration (2026-12-13):** user chose Option C (25/50/75/95% central pointwise paired graph-bootstrap bands) for Figure 1, and the existing single IQR for Figure 2. Preserve the approved mean PDF/PNG and original median; only the mean evaluation plot changes, not wall-time plots or numerical archives. `plot_evaluation_dashboards.py` validates the frozen data and installs the approved mean rather than restoring the former single 95% band. CI uses `--verify-only` to compile without rewriting either figure. All alternatives remain in `figures/fan-chart-options/`. No numerical reruns.

**SNAP/DIMACS10 historical consolidation (2026-12-13):** E041–E052 is now archived as partial evidence, not an active compute campaign. Read [status, provenance, limitations and recovery](notes/experiments/snap-historical-consolidation.md), [results](results/snap/README.md), and [SHA inventories](notes/archive/snap/README.md). Historical workflow files are inert under `notes/archive/snap/source/.github/workflows/`. Do not dispatch or resume obsolete SNAP runs without fresh authorization. Preserve local university-machine archives and check individual job statuses before pruning. E056 and the active manuscript remain independent and protected.

**Active CAS paper figures 1–2:** both evaluation dashboards span 100K (linear 0–100K, log 1–100K), using verified existing numerical arrays and shared y limits. Reproduce with `papers/applied-soft-computing/plot_evaluation_dashboards.py`; workflow publishes only the active two-column PDF and its new vector/PNG figures. No numerical rerun.

**Applied Soft Computing — sole active two-column paper:** use `papers/applied-soft-computing/main.tex` and `main.pdf`; `els-cas-templates/` single-column draft is archived, not active. Compact E056 section uses six matched 10K–10M budget checkpoints and seven-graph historical target attainment; three-graph calibration retained as supplementary only. No reruns. User authorized main publication.

**Applied Soft Computing E056 revision:** Both single-column canonical and root double-column versions include the completed 10M subset. Root format retains its separate methodology; no numerical reruns. User authorized main publication. See papers/applied-soft-computing/HANDOFF.md and compile-applied-soft-computing-e056.yml.

**E056 interim publication:** # Experiment056 — frozen interim ten-million report

User authorized publication and merge of the report and manuscript. Source: 19 successful jobs of run [49021274543](https://github.com/heri-espino/maxkcut/actions/runs/49021274543), frozen snapshot as of 2026-12-13. Seven GW graphs x 30 starts, six graphs x 3 starts x 2 PHS methods, 246 paths and 2.46B directions. G55 GW only. All artifact manifests, trajectories, target tables and backend receipts archived byte-for-byte under data/ and verified against SHA. Both PHS variants: 15 wins / 3 ties / 0 losses on 18 matched paths, versus GW; best-of-start comparison explicitly uses 30 vs 3. Equal directions are not equal time or partitions; CPU-only, descriptive subset, not a completed 71-graph experiment. Full run remains untouched. Earlier 3-graph pilot in sibling dashboard/; its missing serial support is not extrapolated. Regenerate from repository root: python scripts/experiment056_interim10m.py (NumPy 2.2.6, Matplotlib 3.10.8). See Experiment056_Interim_10M_Report.pdf, individual vector figures and CSV tables. Includes 10K, 100K, 1M, 10M matched snapshots; graph-bootstrap mean intervals, median IQR, runtime, and target attainment. No new optimization.

**Experiment038 — historical Parallel HS32 extension (merged archive):** Successful workflow [48756194938](https://github.com/heri-espino/maxkcut/actions/runs/48756194938) produced separate five-method reports and matched-patience and equal-budget analyses. Preserve the historical result trees under `full/parallel-hs32` and `full/refined/parallel-hs32` and the [protocol and recovery log](notes/experiments/experiment038-parallel-hs-extension.md). Earlier failed attempts 48737532217 and 48754580312 are documented there. These are historical mixed-concurrency comparisons; the newer controlled six-method archive and final journal manuscript remain canonical. Merge preserves archived data and code, not a new execution authorization. Do not rerun historical workflows automatically.

**Applied Soft Computing manuscript revision:** six-method G-set results from the merged dashboard collections, including PHS-32/96, are incorporated in the canonical unified manuscript and a shared-source Elsevier CAS entry point. Historical overlays remain descriptive; no numerical reruns or merge without authorization. See `papers/hyperplane-sweep-unified/HANDOFF.md` for frozen provenance and build instructions.

**Experiment038 — extended historical convergence overlay (completed):** [protocol](notes/experiments/experiment038-extended-historical.md), [reports](results/gset/experiment038-patience300/full/extended/). Successful run 49009207745; original three curves preserved exactly through 1,850 attempts, CHS/PHS32/PHS96 added from fresh archive. Mixed factors and starts: descriptive only, not a paired controlled comparison. No new optimization. Keep separate from the fresh-only six-method reports.

**Experiment038 — six-method report-only rebuild (completed):** [protocol](notes/experiments/experiment038-six-method-dashboards.md), [reports](results/gset/experiment038-patience300/full/refined/six-methods/). Successful run 48950814252; 71 graphs x 30 starts x 6 methods (12,780 trajectories), four convergence dashboards and complementary plots. Shared fresh EVA factors within each graph. No new EVA or rounding, no university VM. Preserve historical results and elapsed-time definitions. User authorized integration of PRs #116 and #117 on 2026-12-12.

**Unified manuscript — E054/E055 small-instance validation:** the user requested adding the completed small-instance study to the final main manuscript. Pinned E054/E055 archive data and verification script in `papers/hyperplane-sweep-unified/`; only paper/reporting changes, no merge of experimental branches, no new numerical optimization. Large-graph study remains separate. See manuscript HANDOFF.md.

**Paper compilation and rank-collapse note:** [papers/eva-rank-collapse](papers/eva-rank-collapse/README.md) explains near-planarity of the signed Petersen EVA factors, with a reproducible small numerical check and dual-slack derivation. User explicitly authorized publication of compiled PDFs and merging the paper-only changes into main. The compile workflow builds the four manuscript wrappers and preserves historical scientific caveats; it may fast-forward main only from the inspected base commit after successful compilation and rendering. No university-runner or benchmark changes.

**Repository consolidation (2026-12-02):** Experiment025's historical remote result checkpoint tree (original branch head `6be7074331a79d36d8493230d23f7fc993816ba0`) is integrated alongside the newer compact full-study analyses in `main`. The remote `full/` subtree contains checkpoints for 32 graph directories and is not evidence of complete 71-graph raw publication; the full VM run and separate archive remain distinct. Both pilot and partial full trees are preserved byte-for-byte as Git objects; LFS content and signed-cut records have not been re-audited in this consolidation. The newer local-only execution mode is retained, together with the branch's bounded Git push confirmation, method-specific log staging, serial I/O guard and CI tests. Read [the interruption audit](notes/experiments/experiment025-full-windows-parallel-interruption.md) and [WinError recovery](notes/experiments/experiment025-winerror5-checkpoint-recovery.md). Historical runbooks and workflows refer to former experiment branches; do not recreate them or launch completed runs without explicit authorization. Existing VM-local worktrees and archives were not touched.

**Experiments039–040 — completed archived studies (consolidation 2026-12-02):** [E039 protocol](notes/experiments/experiment039-discrete-refinement.md) and [numerical appendix](results/gset/experiment039-discrete-refinement/full/Experiment039_Numerical_Appendix.pdf): 71 graphs, 30 paired starts, eight refinement arms, 52,320 outcomes including pilot controls. [E040 protocol](notes/experiments/experiment040-record-search.md) and [numerical appendix](results/gset/experiment040-record-search/full/Experiment040_Numerical_Appendix.pdf): eight-hour elite continuation, graph-equal mean archived-reference quality 99.54495% to 99.77071%, 47 graph improvements, 32 reference matches, two candidate exceedances (G35 and G37; not claims of new public records). Compact summaries, editable reports, storage manifests and source retained; raw checkpoints remain on PCAG103A-13. Original branch commits retained in merge history. Do not rerun completed numerics; prospective protocol status lines are historical records.

**Experiment038 — 100-second / 48-start extension:** 71 graphs × 48 paired starts × four methods = 13,632 trajectories; 24 single-thread graph workers on PCAG103A-13. Equal 100-second elapsed search budget (both clocks recorded); KMeansNM stops at stable assignments, any method at a certified global optimum, otherwise no patience or iteration cap. Existing fair-runtime-v2 results and manuscript frozen. Six serial 8-start shards, per-method start SHA checkpoints; final reports in refined/runtime/budget100s-48starts. Full scalar candidate traces and audited record partitions on durable VM archive, compact exact incumbent paths published with SHA manifests. No new EVA solves, no merge. Execution pending.
[Protocol](notes/experiments/experiment038-budget100s-48.md).

**Experiment038 technical manuscript update (2026-12-09):** The collaborative technical contribution in [papers/hyperplane-sweep-experiment038](papers/hyperplane-sweep-experiment038/README.md) now explains the embedding geometry, the Barvinok--Pataki optimal-rank existence bound, and the Burer--Monteiro generic-cost second-order condition behind the conservative p=ceil(sqrt(2(n+1))) choice. It states the regularity/genericity assumptions and cites the O'Carroll et al. Max-Cut counterexamples; rank choice and finite EVA convergence are not global-optimality certificates. Added PHS-B/PHS32 as a synchronous batch of exact tangent-arc sweeps from one frozen incumbent, with work/span complexity, Numba/BLAS parallelization, memory-adaptive subbatches and explicit direction-count accounting. The E052 implementation is CPU-only (no CUDA) and its numerical study is separate from the frozen E038 four-method table; no PHS32 result claim is included. Abstract, introduction and author order remain reserved for collaborators; historical Experiment025 manuscript unchanged. Draft paper branch paper/experiment038-parallel-hs; hosted LaTeX compile required; no numerical rerun and no merge without authorization.

**Experiment038 — fair-runtime-v2:** original four runtime reports completed in run 46563221546 (commit ab63eb9), but KMeansNM's first centroid update was excluded, graph conversion was repeated inside HS/CHS, and Windows CPU time showed 15.625 ms observed granularity with 970 zero-time trajectories. User requested a fair comparison. New deterministic replays time both elapsed and process CPU from identical shared initial cuts; include the first and subsequent needed centroid updates, online Gaussian draws, and scoring/acceptance/stopping; precompute invariant edge/CSR arrays, remove unused CHS inertia diagnostics, warm all four on the actual graph, use 16 graph workers and single numerical threads. Preserve all cut/label/interval sequences and previous source; require exact archived-path audit. Publish the four requested runtime folders together only after all reports pass; historical reports remain available at ab63eb9. CPU quantization is retained and reported, not corrected by inventing timestamps. No new SDP, no merge. Execution pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 — four runtime comparisons:** Centroid Sweep completed/published in run 46548965648 (commit 4acbe596); original elapsed timing is perf_counter search seconds, not CPU seconds. User requests runtime/seconds-median, seconds-mean, cpu-median, cpu-mean. Archived elapsed traces are reused (artifacts 15445327589 and 15445622317); CPU-only deterministic replay on PCAG103A-13 measures cumulative worker process_time_ns, validates every candidate cut, packed label and interval count against SHA-verified original archives, stores per-start checkpoints outside checkout, uses 16 workers, one BLAS/Numba thread. No new EVA or changes to original results. Per-graph IQR or 2,000 paired start bootstrap draws; benchmark IQR of graph medians or 10,000 paired graph bootstrap draws; pointwise, not simultaneous. Actual clock quantization retained. Publication pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 — centroid sweep extension:** user requested E036 centroid-sweep as a fourth arm. 71 graphs × 30 matched E037 starts; frozen EVA, same Gaussian stream, patience 300 and cap 5,000. Exact E036 direction and fallback rules (first real proposal random because t=0 is nonaccepted); timing includes centroid calculation. New start-level SHA checkpoints on PCAG103A-13; independent original signed-edge score audit. Original three methods immutable. Four-method iteration and runtime PDFs, final median/best bars, patience tradeoff, paired graph-bootstrap comparisons, and separate CS trajectory folder; no merge. Numerical validation and publication pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 — time-based convergence:** median/runtime compact reports were published in `febdf0a`; previous raw trajectory export failed on a source manifest byte hash (repository checkout versus VM manifest). Recovery verifies the E037 committed manifest against the recorded SHA using only LF/CRLF variants, matches the VM file hash map, and retains every raw NPZ/JSON checksum and policy check. New runtime curves use observed cumulative post-initial search seconds, graph-equal mean and median, pointwise graph-bootstrap mean CI, and all 71 graph panels. No new optimization, same Experiment038; publication pending. [Protocol](notes/experiments/experiment038-patience300.md).

**Experiment038 report refinements:** original numerical run and 17-page mean/best-of-30 report complete; new median-first report with separate mean graph-bootstrap CIs, timing dashboard, and three 30-start trajectory folders are report-only. Hosted compact generation and read-only PCAG103A-13 export are separate jobs; no optimization, no new experiment number, no merge. See [protocol](notes/experiments/experiment038-patience300.md) and [report workflow](.github/workflows/experiment038-report-refinements.yml). Publication and visual verification pending.

**Experiment038 — prospective adaptive patience extension:** [protocol](notes/experiments/experiment038-patience300.md). Continue the 71 × 30 Experiment037 archived starts (no prefix cut recomputation), independent patience 300 for GW and sweep; natural stable-label stop for KMeansNM. Sensitivity 5–300, 5,000-attempt safety cap with explicit censoring, 16 graph workers on designated idle VM. Preserve raw extensions/checkpoints on VM, publish compact analyses and direct shared-axis dashboard PDF. No new EVA, no merge. Pending synthetic tests and full execution.

**Experiment037 — shared-axis comparison revision (2026-11-27):** Numerical data complete, 482,242 audited records. Earlier 96-page rendering passed in [46072554625](https://github.com/heri-espino/maxkcut/actions/runs/46072554625), publication failed on PDF xref whitespace. User now requests all three methods on the same dashboard. New 44-page report: 2 all-graph aggregates, 30 paired-start pages, 12 individual-graph panels covering all 71. Scoped binary Git attributes fix PDF whitespace checks; original data untouched. Reuse artifact 15229868946 on hosted runner only. New workflow publication pending; no merge without authorization. [Protocol](notes/experiments/experiment037-best-known-dashboards.md).

**Experiment037 dashboard recovery fix (2026-11-27):** hosted recovery [46069574170](https://github.com/heri-espino/maxkcut/actions/runs/46069574170) failed on PDF page 1 title bounds, not numerics. Fixed-size PDF canvas, explicit margins and a real-data preflight now precede all-page validation; diagnostic files retained on failure. Reuse compact artifact 15229868946 only, no VM or numerical rerun. New hosted run and publication remain to be verified. See [incident/protocol](notes/experiments/experiment037-best-known-dashboards.md).

**Experiment037 — numerical computation complete; dashboard-only publication pending (2026-11-27):** [protocol](notes/experiments/experiment037-best-known-dashboards.md). [Run 46065620135](https://github.com/heri-espino/maxkcut/actions/runs/46065620135) passed synthetic tests, 71-graph computation and compact upload; LaTeX failed. User requested dashboards only: 90 individual + 6 aggregate pages in one direct PDF, individual figures and compact data; no LaTeX or separate numerical appendix for E037. Reuse artifact 15229868946 on hosted runner; never rerun compute or touch VM. Keep branch until publication verified; no merge without authorization.

**Required methods overview:** Every appendix must explain each benchmarked algorithm and baseline near the beginning, before numerical results, including its intuitive idea, mathematical proposal, objective and acceptance/stopping rule as implemented. See the shared appendix standard.

## Default numerical appendix format — user instruction (2026-11-26)

Read [the shared LaTeX appendix standard](docs/templates/numerical-appendix/README.md) before authoring any numerical appendix. Use the reusable STIX2 LaTeX style and compile/visually check all pages. Commit the final appendix AND the self-contained editable LaTeX project, all figure PDFs and compact source summaries; retain large trajectories and checkpoints separately on the VM with provenance. This supersedes the earlier PDF-only restriction for the small appendix source and figure assets. No repeated numerical optimization or full audit merely to redesign a report. No unauthorized merges or force-pushes.

## Parallel execution policy — user instruction (2026-11-26)

**Parallelize independent computational workloads by default.** On the university VM PCAG103A-13 (32 user-reported logical processors), target **16 process workers** for numerical experiments, independent graph audits, data processing, and other CPU-bound workloads whenever memory and runner availability permit. This is a default budget, not a guarantee of physical cores or a requirement to oversubscribe a smaller machine. New generic launchers should expose `--workers` (default 16, capped by available CPUs and number of tasks), log requested/effective workers, and record the count in metadata. Historical frozen experiment settings remain historical; this policy supersedes older general 8/32-worker recommendations for new work. Honor explicit per-run instructions.

- Parallelize over independent graphs first, then independent seeds/methods when appropriate; never parallelize dependent iterations of the same adaptive trajectory as though they were independent.
- Use process pools (Windows-safe top-level worker functions and `if __name__ == "__main__":` guard); use one BLAS/OpenMP/MKL/Numba thread per worker, including threadpoolctl limits, to avoid nested oversubscription. Budget memory and I/O; reduce workers if RAM pressure, disk contention, or instability appears. Do not run competing VM jobs or modify an active checkout.
- Preserve deterministic seeds, immutable inputs, independent per-task checkpoints, stable result order, and single-writer aggregation/Git publication. Resume only missing tasks. Verify the same numerical results and audit tolerances with one versus multiple workers before relying on a new parallel implementation; report wall time and actual concurrency, not assumed speedup.
- On GitHub-hosted runners, cap by the allocated CPU count (and memory); never assume 16 logical processors are available. For heavy reporting prefer the VM when idle; parallelize graph-level audit and figure preparation where independent, keeping final PDF assembly and repository writes serial. Never repeat completed numerical computation just to regenerate reports.

**Experiment035 — complete and independently audited (2026-11-26):** run [45816398818](https://github.com/heri-espino/maxkcut/actions/runs/45816398818), result commit `ae82791f429ecc6dad36938c2b60775fb74c86cf`. 71 graphs × 16 paired starts; 422,348 new candidate records, zero new EVA solves or numerical fallbacks. At patience 100, GW +2.697%, Sweep +4.496% (advantage +1.800 pp, 95% graph-bootstrap interval [1.492, 2.119]); 69 wins, 2 ties. [Results](results/gset/experiment035-patience-sensitivity/full/report.md). A standalone 12-page numerical appendix includes every existing vector figure and explanations. Rebuild from the audited output with `python scripts/experiment035_numerical_appendix.py results/gset/experiment035-patience-sensitivity/full Experiment035_Numerical_Appendix.pdf` (install `reportlab` and `pymupdf`). No numerical rerun, no requirement to publish raw outputs for every future experiment; retain source, audit data and a single PDF report. No merge without authorization.

**Experiment034 — prospective adaptive continuation:** [Protocol](notes/experiments/experiment034-adaptive-hyperplane-sweep.md). Continue frozen E033 archived 100-draw histories, five consecutive joint non-improvements, 1,000 total cap. No EVA, no repeated E033 search, no active VM worktree modifications. Results pending independent audit; no merge without authorization.

**EXPERIMENT032 — COMPLETE, INDEPENDENTLY VERIFIED ALL-71 GW AND K-MeansNM FIELD-ROUNDING STUDY (2026-11-16):** Using 71 historical SHA-verified EVA factors (59 Experiment002, nine Experiment003, three Experiment021), exactly 50 common Gaussian normals each for GW/Y, GW/-WY, K-MeansNM/Y and K-MeansNM/-WY produced **14,200 original signed Max-Cut partitions and complete K-Means Lloyd best-so-far traces**, all independently rescored/archived in [successful Actions run #44012539461](https://github.com/heri-espino/maxkcut/actions/runs/44012539461). [Full signed-cut results](results/gset/experiment032-all-gset-field-rounding/report.md), [71 paired graph statistics](results/gset/experiment032-all-gset-field-rounding/per_graph.csv), [every packed partition/trial trace and factor SHA manifest](results/gset/experiment032-all-gset-field-rounding/graphs/), [scientific protocol](notes/experiments/experiment032-all-gset-field-rounding.md), [reproducible graph figures](documents/presentations/assets/experiment032_field_effect_by_weight_type.svg), [fully verified 111-slide Marp deck](documents/presentations/maxkcut_full_research_001_025.marp.md). Equal-graph mean relative change -H versus Y: GW **+0.000198%** and K-MeansNM **+0.023957%** (positive-only +0.001531%, signed +0.045759%); **42/3/26** KM graphwise wins/ties/losses. Signed planar and toroidal graphs improve on average but signed random graphs worsen; 50 rounds sample rounding randomness **conditional on one EVA factor per graph**, not 50 independent optimizations. There were **zero EVA/SDP solves, zero Flip/KL/ILS**, no changes to frozen historical factors or the active Experiment025 VM worktree. Full audit complete; experiment workflow manually dispatched only, never rerun saved numerics to update slides. PR #89 may be reviewed but **must not be merged without explicit authorization**.

**EXPERIMENT031 — SIGNED-EDGE GW GEOMETRY COMPLETE / INDEPENDENTLY AUDITED (2026-11-16):** New [research protocol, exact findings, uncertainty and caveats](notes/experiments/experiment031-signed-gw-geometry.md), [frozen-factor driver](scripts/experiment031_signed_gw_geometry.py), [six synthetic tests](tests/test_experiment031_signed_gw_geometry.py), [stdlib figure generator](scripts/experiment031_plot_geometry.py), and verified [complete output archive](results/gset/experiment031-signed-gw-geometry/). Exactly 1,000 SHA-matched archived Experiment028/029 EVA factors, five canonical G-set graphs × 100 seeds × p=41 and 800, 16 matched normals per factor: **16,000 paired hyperplanes and 48,000 packed signed feasible cut evaluations**, all individually re-scored by hosted Actions #44006548472 (all 3 jobs passed). Never ran EVA/SDP/K-Means/KL/ILS. At p=41 positive-vs-negative mean angles G6 106.39°/73.64°, G11 144.64°/35.69°, G18 120.27°/57.76°. GW Y-vs--H signs differ under finite EVA convergence by <0.01% of vertex projections, while negative-neighbor field ablation at fixed Y changes 11–16% on signed graphs; G1/G14 positive-only controls show 0 ablation. The ablation is NOT reoptimization. [Source reproducible figures](results/gset/experiment031-signed-gw-geometry/signed_edge_angles.svg) and [field projection chart](results/gset/experiment031-signed-gw-geometry/gw_negative_field_ablation.svg) are preserved. Original Windows runner workflow is **manual-only**, to prevent reruns; NO changes to old factors, experiment030 PR #87, Experiment025 raw VM data, or optimizer source. Keep archived 1000 cases, 16k hyperplane trials, full packed labels and their manifests immutable. PR #88 is unmerged; **no merge without explicit authorization**.

**EXPERIMENT030 — COMPLETED, INDEPENDENTLY AUDITED SIGNED FIELD WEIGHTING STUDY (2026-11-16 UTC):** Six antipodal K-MeansNM methods on the **1,000 frozen Experiment028/029 EVA factors** (G1/G6/G11/G14/G18 × 100 EVA seeds × p=41,p=800), yielding **6,000 original signed hard-cut scores, exact packed labels, and 104,242 full clustering-iteration records**. NO new EVA/SDP solve. [Detailed protocol and qualified findings](notes/experiments/experiment030-local-field-clustering.md), [numerical report](results/gset/experiment030-local-field-clustering/report.md), [all 6,000 rows](results/gset/experiment030-local-field-clustering/all_rounds.csv), [source-reproducible chart](results/gset/experiment030-local-field-clustering/raw_field_relative_effects.svg), and [complete per-graph archives](results/gset/experiment030-local-field-clustering/graphs/) are committed. Raw -H means improve on G11/G18 and worsen on G14; mean equal-graph relative changes +0.0602% (p=41), +0.0349% (p=800), without universal dominance. Minimum observed cosine between Y and normalized -H exceeded 0.9999996, confirming local-field magnitude rather than angular difference as primary source of new clustering behavior. The original Actions run #43965555603 passed hosted validation and Windows computation but had a trivial report-format publication failure; [hosted-only recovery/audit #43966589165](https://github.com/heri-espino/maxkcut/actions/runs/43966589165) passed a second independent 6,000-score audit and saved all outputs, without numerical redo. The original workflow is **manual-only** and one-time recovery workflow was deleted. **Do not rerun Experiment028/029 EVA or Experiment030 clustering merely for reporting; keep source factors frozen, do not modify Experiment025 VM worktree, and do not merge PR #87 without explicit authorization.**

**EXPERIMENT029 — COMPLETE AND VERIFIED 100-SEED K-MeansNM RANK STUDY (2026-11-16 UTC):** G1/G6/G11/G14/G18 (800 vertices), p=41 versus p=800, 100 independent EVA seeds each. 950 newly solved factors plus 50 reused Experiment028 factors produced **1,000 converged factor cases and original signed hard cuts**, with **500 paired rank contrasts**. [Protocol and interpretation](notes/experiments/experiment029-eva-kmeansnm-100seed.md), [numerical results](results/gset/experiment029-eva-kmeansnm-100seed/report.md), [per-seed data](results/gset/experiment029-eva-kmeansnm-100seed/all_runs.csv), and [complete factor/partition/sweep archive](results/gset/experiment029-eva-kmeansnm-100seed/runs/) are preserved. The mean equal-graph relative cut effect (full minus default) is −0.0477%, all five 95% paired-bootstrap intervals include zero, and p=800 costs 11–14× EVA compute. [Successful independent hosted audit and archive run 43814521921](https://github.com/heri-espino/maxkcut/actions/runs/43814521921) SHA-checked all 950 new factors and hard partitions, uploaded **1,900 LFS binary file paths (~2.45 GB)** plus exact sweep histories. Unique LFS object count is lower because partitions repeat exactly across seeds; do NOT confuse distinct file paths with distinct blob hashes. The [primary workflow](.github/workflows/experiment029-eva-kmeansnm-100seed.yml) is manual-only; NEVER repeat completed Experiment028/029 solves for reporting. Prior EVA factors and Experiment025 artifacts untouched. **Experiment028 PR #85 was merged into main on 2026-11-16, preserving ancestry. Experiment029 PR #86 is the approved integration route to main; no new numerical computation is required.**

**EXPERIMENT028 — COMPLETED 50-SOLVE/150-CUT RANK STUDY (2026-11-16 UTC):** The five-graph, five-seed pilot used G1/G6/G11/G14/G18 (n=800), EVA widths p=41 versus p=800, original signed GW, K-Means2N, and K-MeansNM. [Detailed experiment and verification](notes/experiments/experiment028-eva-fullrank-pilot.md), [numerical report](results/gset/experiment028-eva-fullrank-pilot/report.md), [saved case/factor archives](results/gset/experiment028-eva-fullrank-pilot/runs/), [successful Git LFS archive workflow](https://github.com/heri-espino/maxkcut/actions/runs/43807897402). 50/50 factors converged by internal angular stopping, 150/150 original cuts archived, 100 LFS objects uploaded and SHA-checked. On mean graph-normalized cuts p=n did NOT consistently improve GW (−0.4303%), K-Means2N (−0.2197%), or K-MeansNM (−0.1046%). It cost ~11–14× more EVA compute. All historical EVA factors/Experiment025 outputs remain frozen. **NEVER repeat the completed Experiment028 solves merely for reporting; use the archived factors and per-sweep logs. No merge without explicit authorization.**

**Document organization (2026-11-14):** Human-facing presentation and
monograph collections are now under [`documents/`](documents/README.md).
Use `documents/presentations/` and `documents/monographs/eva-maxcut/` instead of
historical paths. See `documents/AGENTS.md` and the SHA256 migration manifest.
Do not move `papers/hyperplane-sweep/` while its manuscript PR is open, and do
not touch university VM experimental data as part of layout cleanup.


**Mathematical monograph (2026-11-14):** The independent [EVA/Max-Cut SDP monograph](documents/monographs/eva-maxcut/README.md) lives under `documents/monographs/eva-maxcut/`. It has its own `AGENTS.md`, modular `main.tex` with 20 `sections/` inputs, reproducible nontrivial examples, numerical outputs, plots, and a verified compiled PDF. Preserve these source and binary artifacts together. Its small analytic verification (`python code/check_examples.py` from that directory) is not the G-set optimization and must not be confused with or used to rerun the archived experiment workflows.

**NEW MARP RESEARCH PRESENTATION (2026-11-03, stacked on draft analysis PR #75):** [Experiments001–025 94-slide deck](documents/presentations/maxkcut_full_research_001_025.marp.md), 12 deterministic committed results SVGs, [figure generator and reproducibility runbook](documents/presentations/EXPERIMENT025_PRESENTATION.md), hosted [GitHub Actions export workflow](.github/workflows/experiment025-marp-presentation.yml). It compares the complete 71×18 best-of-16 aggregate against refined GW-RR by graph, random/planar-family/toroidal labels, positive/signed weight type and measured original-edge degree, transitivity and negative fraction. Original 74-slide 001–023 deck preserved. No new EVA/SDP/refinement. Graphwise method winners, reference candidates and structural associations are DESCRIPTIVE; full per-seed archive/rescore and off-VM backup remain pending. Exports are PDF/PPTX/HTML Actions artifacts, not yet verified permanent binaries. Avoid touching the university VM results branch; perform slide builds on ubuntu-latest only.

**EXPERIMENT025 PROVISIONAL AGGREGATE ANALYSIS — DRAFT (2026-11-03):** User supplied local-only compact `full_best_final_by_graph.csv` (1,278 rows, SHA256 `8a9d84cfc35f1d424519b862676facc288a6366bc1820e52975a2bf76678de6c`). A reproducible no-optimization analysis has been added to the analysis PR: `scripts/experiment025-analyze-aggregate.py`, [methodology and full report](notes/experiments/experiment025-aggregate-analysis.md), graph winners and method ranking CSVs. Equal-graph mean relative gain vs **refined GW-RR** is highest for `hyperplane-sweep` (+0.318%), but it is **not established to dominate near-ranked methods**. Eight graphs provisionally exceed the *archived feasible reference*; confirm independently before claiming a record. Six MST arms reproduce GW's 71 best/mean aggregates exactly, and EM-Hard equals EM-CEM in aggregate. **This is aggregate-only; matched per-seed inference, independent original signed-graph rescore, and a verified off-VM raw archive are still pending.** Do not rerun EVA or any of the 20,448 completed refinements, or merge provisional aggregate claims as final scientific results.

**EXPERIMENT025 FULL LOCAL COMPUTE COMPLETE — NEWEST STATUS (2026-11-03):** The user-provided Windows VM scheduler and a subsequent independent `python -m maxkcut.experiment025_bestcut summary --phase full` reported **1,278/1,278 full graph-method cells; 71/71 graphs × 18/18 methods × 16/16 GW seeds = 20,448/20,448 recorded finished seed checkpoints; all_complete=true**. Every method has 1,136/1,136 seeds. The local-only run exited normally at G81, and the compact `analysis/full_preview.md` was generated. **This completes the computational sweep only.** It does NOT establish independently audited winning cuts, off-VM backup, paired significance, or GitHub publication. Full raw NPZ/JSONL/log archives still reside **only on the university VM** according to its last output. **DO NOT rerun optimization, recompute EVA/SDP, reset/clean/pull/checkout the local raw data, or push unpublished LFS history.** Read [dated 100%-coverage milestone](notes/experiments/experiment025-full-local-computation-2026-11-03.md) and [VM operations guide](docs/university-vm-experiment025-operations.md). Prepare verified off-VM backup, independent original signed-cut partition audit, matched-seed GW analysis, then clean-worktree compact publication. Older 755/1,278 status notes below are **superseded historical snapshots**, not current state.

**ROOT CAUSE REFINED (2026-11-03):** The user supplied all three G56/G54/G67 tracebacks: each is WinError 5 on atomic best.json checkpoint replacement, matching G44, and each parallel log ran the **unguarded** `python -m maxkcut.experiment025_bestcut single`. The local-only PR #70 scheduler has now been patched to invoke the scoped `scripts/experiment025-windows-io-guard.py` wrapper with regression tests (PR state/deployment must still be verified). The specific OS process holding/denying access remains unknown; no numerical algorithm failure has been shown. **Do not overwrite the VM's working PowerShell local-only launcher or raw results.** See [incident evidence](notes/experiments/experiment025-windows-local-recovery-2026-11-03.md).

**EXPERIMENT025 ADDITIONAL LOCAL INTERRUPTION (2026-11-03):** User reported three new failures after restarting local-only full benchmark: G56/mst-l2-longest, G54/mst-l2-multicut, G67/cutaware-kmeans (each exit 1). Other graph workers saved current chunks and stopped; **root causes unverified until the actual VM log tracebacks are read**. Read the [dated incident addendum](notes/experiments/experiment025-windows-local-recovery-2026-11-03.md) before recommending recovery. Preserve local checkpoints; do not infer failure class from exit 1 or reset/pull over local-only worktree.

# AGENTS.md — Research and coding agent instructions

**CURRENT EXPERIMENT025 UNIVERSITY VM HANDOFF (2026-11-03):** Read [the canonical Windows VM operations and GitHub Actions decision runbook](docs/university-vm-experiment025-operations.md) **and** [the exact G44 WinError recovery record](notes/experiments/experiment025-windows-local-recovery-2026-11-03.md) before giving VM commands or changing Experiment025. The user reported **restarting the full, local-only run** after a successful G44/multigroup-k8 seed-1 guarded recovery; GitHub cannot show the live VM process or unpublished local checkpoints. Last **user-observed local snapshot**: 755/1,278 complete graph-method cells, 59.08%, with 523 remaining incomplete cells; this is a dated snapshot, NOT current live completion. The university VM worktree was observed at C:\Users\175199\maxkcut with Conda at C:\Users\175199\AppData\Local\miniconda3\envs\maxkcut\python.exe, Windows PowerShell 5.1, runner name PCAG103A-13, 32 user-reported logical processors. Prefer user-executed direct PowerShell for full numerical runs, Actions for short CI/preflight only when that machine is idle. **Never pull/reset/checkout/clean or launch competing work while VM computation is live; preserve local raw results, do not recompute EVA/SDP, source SHA 99c0b15ea1309f1a0931e3baba6735f79a1eb6622567d8f27e66be13a898f8ad.** Local-only scripts are implemented on the VM / proposed in [PR #70](https://github.com/heri-espino/maxkcut/pull/70) but may be absent from the remote results branch; verify versions before claiming deployment. Separate compact GitHub publication from full verified off-VM backup.


**Optional visualization and branch hygiene (2026-11-03):** The read-only Experiment004 geometry dashboard has been integrated into `main` as the optional `maxkcut_viz` package (`pip install -e ".[viz]"`), deliberately **outside** `src/maxkcut/` so the Experiment025 source hash and already archived trajectories remain unchanged. See [geometry documentation](docs/geometry-dashboard.md). Historical merged-PR branch deletion uses a [SHA-pinned inventory](notes/maintenance/branch-cleanup-inventory.json) and [fail-closed script](scripts/maintenance/prune_merged_branches.py), never a wildcard deletion. An otherwise-unreachable merged branch tip must first be preserved under a verified remote Git tag `archive/merged/<branch>`. Protect `main`, live `experiment025-results`, and all six unmerged historic research branches. Use a separate `main` worktree to visualize while the university VM is publishing results. Do not merge numerical Experiment025 outputs until independently verified complete.
**Cleanup VERIFIED:** [Actions #41660307392](https://github.com/heri-espino/maxkcut/actions/runs/41660307392) deleted **62/62** SHA-verified merged-PR heads; created/confirmed **31** archival tags for unique historic tips; all six unmerged research branches and both active branches survived. See [the verified report](notes/maintenance/branch-cleanup-verified-2026-11-03.md). Nine branches remain, including the merged PR #69 maintenance head. Do not recompute EVA or mistake the visualization integration for Experiment025 numerical completion.

**CURRENT EXECUTION EVIDENCE (2026-11-03):** [Experiment025 successful pilot and parallel VM handoff](notes/experiments/experiment025-successful-pilot-parallel-vm.md) audits [run #41570037856](https://github.com/heri-espino/maxkcut/actions/runs/41570037856): **54/54 successful NUMERICAL pilot jobs** (G1, G11, G14 × 18 methods), but **ONLY seed 1/16**, all method statuses partially_refined, **NO full-quality 71-graph coverage**. Successful checkpoints and JSONL/NPZ iteration histories exist on experiment025-results at 9dafbf02; none of these pilot cuts should enter full conclusions. Earlier statements claiming no successful numerical pilot are historical and superseded by this audit.

**CURRENT DIRECT-VM EXECUTION PREFERENCE:** The shared university PCAG103A-13 is Windows 11, built-in Windows PowerShell 5.1, existing Conda maxkcut, Git/LFS. User prefers a **direct PowerShell** full-quality run instead of 20,448 separate Actions jobs. scripts/experiment025-vm.ps1 accepts -Workers 1..32; for -Workers > 1 scripts/experiment025-parallel.py runs one method/seed chunk per subprocess, parallel **across graphs** only, with ONE serialized Git checkpoint publisher and immutable EVA factors. Recommended full command: powershell.exe -NoProfile -File .\scripts\experiment025-vm.ps1 -Phase full -AllGraphs -Workers 32, but reduce to 4/8 for RAM pressure. The new script/Powershell integration must exist on experiment025-results before the wrapper switches to it; keep optimizer src/maxkcut/*.py identical to frozen source hash 99c0b15ea1309f1a0931e3baba6735f79a1eb6622567d8f27e66be13a898f8ad. Never run concurrent independent Git writers or rerun EVA/SDP. This scheduler is **not yet performance-benchmarked on the VM**. Read the runbook and tests before production.


This file is the **canonical instruction set for AI coding agents** working in this repository. Read it **before editing any code or documentation**, then read `docs/agent-guide.md`, `docs/architecture.md`, and the source-grounded notes relevant to the task.

**Current project-state index:** [RESEARCH_HANDOFF.md](RESEARCH_HANDOFF.md) summarizes the research chronology, primary sources, archived Experiments001–021 (with gaps explicitly noted), verified 71-graph/31,950-search Experiment021 status, and pointers to reproducible details. Read it to orient yourself; this AGENTS.md remains authoritative for rules.

## Project identity

**Name:** `maxkcut`. **Purpose:** research and reproducible experiments on Max-Cut and Max-$k$-Cut, using semidefinite programming (SDP), randomized rounding, and clustering-based rounding. Primary motivation: Rodríguez Fernández (2021), Chapters 6–7. Do not conflate chapter 6 **G-set Max-Cut** with chapter 7 **A/B/C/D random-graph Max-$k$-Cut**.

This project is early-stage research infrastructure, **not** a mathematically certified solver. Distinguish source-grounded results, our derivations, conjectures, hypotheses, implementation, and newly reproduced measurements.

**Research presentation:** `documents/presentations/maxkcut_research_journey.marp.md` is a source-grounded 45-slide Marp summary of Experiments001–021; `documents/presentations/build_assets.py` regenerates its SVG diagrams. Verify numbers from Experiment021 CSV/report and preserve source/data caveats when editing. See `documents/presentations/README.md`. The deck is documentation, not a new numerical experiment.

**Experiment025 PowerShell 5.1 detached HEAD regression (2026-11-02):** New run #41538460202 passed both hosted tests and Windows university Conda preflight, then its first G1/GW pilot job failed on `.Trim()` even after `[string](& git branch --show-current)`; Windows PowerShell returned null. Replace both branch readings with dot-sourced `scripts/experiment025-git-branch.ps1` `Get-Experiment025GitBranch`, which explicitly returns empty on null, and test this behavior using a real detached HEAD under hosted Windows PowerShell 5.1 CI before another numerical run. This is an execution fix, not a numerical change. Do not claim successful seed until a signed cut archive is pushed.

**Experiment025 detached-HEAD and cross-platform source hash incident (2026-11-02):** GitHub run #41534228271 passed all preflights (Windows PowerShell 5.1, PCAG103A-13, existing maxkcut Conda, 71 references) but all 9 pilot jobs failed before Python because `git branch --show-current` is empty on an Actions detached-HEAD checkout and the script called `.Trim()` on null. Treat blank branch as expected and then safely switch to `experiment025-results`. Also normalize CRLF to LF when computing the Python optimizer source SHA256, so Linux hosted test preparation and Windows university scientific execution agree. No seed had completed and no numerical results may be claimed for this failure. Test both behaviors on every update and keep previously saved EVA factors untouched.

**University Windows Actions environment recovery (2026-11-02):** Runner PCAG103A-13 is Windows 11 with Windows PowerShell 5.1, Git/LFS and existing `maxkcut` Conda. Its Actions jobs previously failed after checkout with `pwsh: command not found`. All Windows experiment steps must use `shell: powershell`, not `pwsh`; allow the existing Conda installation, discover `maxkcut` via Conda JSON/env prefix, then use its exact python.exe and DLL paths. The seed-round workflow MUST gate the 54-case pilot/1278-case full matrix on the non-mutating scripts/experiment025-windows-preflight.ps1 smoke test. `MAXKCUT_CONDA_PREFIX` is an optional repository Actions variable for custom university installations; never install or upgrade Conda/PowerShell on shared PCs without authorization. Verify no numerical results were recorded for failed setup-only jobs. Prior run #41526784028 did not reach Python optimization.

**Experiment025 seed-first workflow (current preferred execution):** See notes/experiments/experiment025-seed-first.md. One GitHub workflow dispatch selects a 1-based GW seed 1..16, and internally runs ALL 71 G-set graphs × ALL 18 methods for that one seed on PCAG103A-13. Six sequential reusable stages of 213 graph-method jobs avoid GitHub's 256-matrix ceiling; one graph-method-seed job writes best-ever original signed Max-Cut and iteration journals. New --seed-index (0..15) Python and -Seed (1..16) PowerShell entrypoints aggregate ALL completed seed archives, even when seed rounds execute out of order. Seed-progress analysis enforces exact common prefixes 1..k for fair per-method winners and describes topology families. Never impute missing seed results or overwrite prior EVA factors. Runner requires only the three existing labels `self-hosted`, `Windows`, `X64`, with explicit `RUNNER_NAME=PCAG103A-13` verification. Source SHA, LFS checkpoints, signed partition verification and eventual results PR still mandatory.

**Experiment025 dedicated GitHub Actions option:** [Actions runbook](notes/experiments/experiment025-actions-pcag103a13.md) and [workflow](.github/workflows/experiment025-quality-first.yml) route only to self-hosted Windows X64 PCAG103A-13, matching the runner's actual three default labels and verifying `RUNNER_NAME=PCAG103A-13`. The workflow is manual-only, dispatching 54 small pilot cells, six non-overlapping full batches of 213 graph-method cells (<=256 per GitHub matrix), or one retry/coverage. All 16 common GW directions undergo full refinement per method; winning cut is max ever visited, not last state. All cuts, progress journals, best partitions and trace files stay in LFS-backed experiment025-results, with source SHA256 safeguards and separate results PR. One full-batch dispatch at a time: concurrent pending runs can replace each other. Runner label setup and any workflow dispatch must be done by the user; the GitHub connector cannot change runner labels or start new workflow runs.

**Experiment025 durable VM operation (2026-11-02):** [VM runbook](notes/experiments/experiment025-vm-runbook.md), [PowerShell runner](scripts/experiment025-vm.ps1), [manual Actions fallback](.github/workflows/experiment025-quality-first.yml). The old queued Actions run #41426842790 is cancelled. Run from the **latest tested main source** on a clean dedicated experiment025-results branch; every graph-method seed fingerprint includes a source-tree SHA256, unaffected by result-only commits. Existing optimized EVA factors are loaded read-only; do NOT restart EVA. ALL iteration scores stay on persistent disk, while record-best binary partitions and large JSONL journals are under scoped Git LFS; remote checkpoints occur once per 16-seed method by default, or per 4-seed batch if explicitly requested. Refuse to continue after Git push/LFS failures or if source fingerprints differ. Run first the three-graph pilot, then full graphs, then complete coverage, and merge the later results PR after verification. Never run the old monolithic six-hour per-graph workflow or pretend a queued job proves numerical success.

**Experiment025 best-ever rule:** User explicitly wants MAXIMUM signed cut ever encountered, **not** final/last iterate and **not** computational runtime ranking. Follow [Experiment025 protocol](notes/experiments/experiment025-gw16-bestcut-quality.md). For every one of 16 shared GW hyperplanes and 18 method protocols on 71 graphs, independently refine raw -> Flip -> KL -> ILS. Backward-compatible iteration callbacks emit original signed cut scores after meaningful initializer iterations, Flip sweeps, KL passes and ILS cycles; the [IterationJournal](src/maxkcut/experiment025_journal.py) preserves every event and versioned binaries for each strictly improving best. Distinguish current ILS walking cut from best-so-far partition. A partial crash is resumable: 4 new seeds per checkpoint and GitHub push. Stage partition archives retain legacy key Final but **its cut is BEST SEEN**, not last accepted iterate. Do not merge future numerical results as completed until 16-of-16 verified graph-method coverage, and do not overwrite earlier completed Experiment data. Time limits may exist as unavoidable GitHub platform safeguards but are not a method selection objective.

**Experiment024 paired-start rule:** See `notes/experiments/experiment024-paired-gw16.md`. Each graph has exactly 16 source-audited unit Gaussian GW directions, all 18 algorithms receive the same directions and GW incumbent; the best raw of 16 is refined **once**. Exact original signed cut scores, 16 raw partitions, shared seed/factor SHA and runtime are archived. GW-randomized rounding is the primary baseline. Multi-group, K-MeansNM, cut-aware and hyperplane variants must use the input GW normal explicitly; EM receives its GW partition as a probability anchor. Exact full-vector MST is deterministic, so its arms are **GW-incumbent + deterministic MST HYBRIDS**, not 16 independently seeded MSTs. Distinguish matched initializations from matched total cut evaluations or wall-clock. Do not alter Experiment023 in-flight results, and archive follow-up numerical outputs through a results PR if the implementation PR has already been merged.

**Experiment023 baseline/reference requirement:** `gw-rr` means unmodified Goemans–Williamson random hyperplane (`FJ_EVA`); it is the primary comparator on frozen factors. K-MeansNM remains secondary. The per-graph best-known feasible reference is derived in `src/maxkcut/experiment023_references.py` from all 71 Experiment021 archived cuts, Experiment013 G63=26917, and the 17 literature toroidal rows in `src/maxkcut/references.py`. Report source and conditional proven-optimum status; never confuse observed feasible values with upper bounds. `tests/test_experiment023_references.py` and `tests/test_experiment023_methods.py` guard this. Full numerical results require verified runner outputs, not merely workflow commit.

**Experiment022 (retrospective, separate from equal-budget experiments):** `notes/experiments/experiment022-graph-structure-methods.md` and `src/maxkcut/graph_structure_methods.py` compare the complete Experiment021 scores across original random/planar-family/toroidal graph generators; saved CSVs and SVGs are in `results/gset/experiment022-graph-structure-methods/`. The external classification is audited against canonical signed edges (notably G48–G50 are all positive). The benchmark's `planar` generator label does not imply strict planar graph topology. All outputs are **retrospective**, not additional or budget-matched optimizations. Full structural feature extraction requires running the read-only script on the canonical files; never claim those complete features exist until recorded.

**Experiment022 historic-method extension:** `src/maxkcut/historical_structure_comparison.py` and `tests/test_historical_structure_comparison.py` audit frozen Experiment002/003/008/009/012/013/016/017/018/019 summaries (and record unverified/missing historical summary paths). Persisted `historical_*.csv` files compare 62-graph **raw rounding only** (GW/FJ, KMeans2N, KMeansNM) separately from G63-only **MST, EM, cut-aware and KL/ILS pilots**. Never pool 20-start raw scores with 50-start four-stage Experiment021, or describe elite EM's retained 26,917 as a newly found solution. Figure reproduction: `scripts/plot_experiment022_historical.py`. All method family coverage and resource differences must accompany plots.

**Experiment023 (new long-running compute campaign):** `notes/experiments/experiment023-all-method-topology.md`, `src/maxkcut/experiment023_methods.py`, `tests/test_experiment023_methods.py`, and `scripts/experiment023-windows.ps1`. The branch-scoped `.github/workflows/experiment023-method-topology.yml` is a **one-time user-authorized expensive run**: pilot random/planar/toroidal graphs must pass before its 71-graph matrix. Frozen EVA sources only; original graph SHA and factor SHA must match. Save Round/Flip/KL/Final partitions, clock budgets, algorithm-specific preprocessing and failure/timeout statuses. Never claim the 1,207-cell coverage complete unless the published final coverage gate passed. This run compares 17 *representative* protocols of missing method families, not every historical hyperparameter combination; elite inherited-source EM is deliberately excluded from the primary no-elite panel. The `control-tabu` refiner is a separate axis; no equal-work or universal approximation guarantee is implied.

## Must-read paths

- `docs/index.md`, `docs/architecture.md`, `docs/experiments.md`, `docs/experiment-archives.md`, `docs/gset-reference-values.md`, `docs/research.md`: documentation site, design, experimental protocol, sources.
- `notes/background/README.md` and `notes/background/{01..05}-*.md`: theory and prior-art map.
- `notes/experiments/gset-cvxpy-reproduction.md`: reproduction limits and sample commands.
- `src/maxkcut/`: **all production Python code**.
- `tests/`: synthetic correctness tests.
- `environment.yml` and `pyproject.toml`: authoritative Conda environment and package metadata.

## Directory contract

```text
src/maxkcut/       reusable importable algorithms including sparse local search and sweep
scripts/           thin, backwards-compatible entry points only
tests/             fast, deterministic unit tests; small numerical smoke tests
notes/background/  sources, derivations, prior art; cite exact pages
notes/experiments/ research questions, commands, metrics, figures and reproducibility logs
docs/              Sphinx + Furo + MyST; includes API and agent docs
data/              canonical complete 71 G-set original text instances
G-Set/             legacy MATLAB graphs; preserve raw data and provenance
reports/           generated/ignored output, not a source of truth for published results
.github/workflows/ heavy work is manual-only
```

When contributing a new experiment, **add reusable numerical routines under `src/maxkcut/`**, a thin experiment entry under `scripts/` (or a CLI option), a corresponding test under `tests/`, and a new descriptive note under `notes/experiments/`. Never hide the only implementation in a notebook or Sphinx configuration.

## Mathematical invariants (must preserve)

1. Graph (G=(V,E,w)) is undirected and symmetrically weighted. For labels (c(i)\in\{0,\ldots,k-1\}), the objective is
   [
   F(c)=\sum_{i<j}w_{ij}\mathbf1[c(i)\ne c(j)].
   ]
2. Use the weighted Laplacian (L=D-W), (D_{ii}=\sum_j w_{ij}).
3. The SDP for (k\ge2) is
   [
   \max_{X\succeq0,\operatorname{diag}(X)=1}
     \frac{k-1}{2k}\operatorname{Tr}(LX),
     \quad X_{ij}\ge -1/(k-1)\ (k>2).
   ]
4. The (k=2) constraint (X_{ij}\ge-1) is redundant and may be omitted. **Do not omit** the (k>2) lower bound.
5. An approximate solver may return a slightly indefinite Gram matrix. The
   rounding-only PSD clip/row-normalization path is governed by a documented
   relative negative-eigenvalue threshold (currently 1e-3), warns and logs
   original defects. **Never** call the repaired matrix a certified optimum,
   original feasible SDP point, or valid dual upper bound; for (k>2) pairwise
   lower bounds may not survive repair. Reject substantial defects, and
   tighten solver tolerances before scientific claims.
6. The factorization is a Gram representation (X\approx VV^\top) with **one row per graph vertex**. PSD clipping/projection may change constraints, so log repairs and validate.
7. **GW (k=2):** one Gaussian hyperplane. **Frieze–Jerrum (k>2):** maximum projection on (k) independent **unnormalized** Gaussian directions. **Spherical (k)-means:** normalized centroids updated by cosine similarity.
8. **K-MeansNM (k=2):** antipodal initialization representing the paired GW initial partition; preserve the highest **actual cut** encountered, including the starting state. K-Means2N uses independent initialization.
9. **Clustering distortion/inertia is not the graph cut objective.** Measure and optimize each under its correct name.
10. For signed weights, shifting AIG or CG denominators requires documented formulas; **never** interpret raw cut divided by the primal SDP score as a universal approximation ratio.
11. A numerical maximization **primal objective is not automatically a certified upper bound**. Approximate solver statuses, PSD residuals, eigenvalue clipping, and dual bounds are separate concerns.

## Data provenance, claims, and citations

- Persist the **normalized weighted graph** and all rounded partitions
  using the default `src/maxkcut/archive.py` mechanism, plus graph SHA256,
  Git SHA, versions, input settings and solver diagnostics. Never overwrite
  finished archive directories; do not save one giant full Gram matrix per
  restart. Failed/incomplete archives must not be treated as successes.
- The **default remains 20 restarts per method**, not 100. Statistical
  inference must use all scores, not just maxima, and distinguish matched
  GW/K-MeansNM starts from independent K-Means2N starts. Repeated restarts
  on one graph do not constitute independent G-set instances.
- Canonical G11 optimum **564** has a matching, theoretically justified
  upper bound in Glass and Feder (2026), Table 1
  (https://arxiv.org/html/2606.28478). Other G-set reference numbers
  must be labeled as proven optimum, best-known feasible cut or upper
  bound as appropriate. Verify identity of local weighted graph before
  applying the published result.
- `data/G*.txt` is now the **canonical complete 71-instance G-set**,
  including G81; the legacy `G-Set/*.mat` remains for past experiments.
  Both CLIs default to `data/` but honor `--gset-dir G-Set`. Before
  claiming that old G11 cuts apply to canonical G11, compare all weighted
  edges with `maxkcut-sweep --compare-inputs`.
- Published Glass–Feder Table 1 covers only 17 toroidal graphs. Never
  label a best-known cut as a proven optimum unless its independent valid
  upper bound coincides. The automatic comparison.csv must distinguish
  absent, best-known, proven, size mismatches and apparent bound violations.
- Maintain immutable original `G-Set/*.mat` input files. Verify identifiers, sizes and hashes before publishing results. Some checked-in graph identifiers do not match the canonical G-set enumeration; document, don't silently rename.
- Ground a claim in the original dissertation/paper or in a **reproducible experimental artifact**. Cite sections, equations and PDF pages. Do not claim a new theorem from benchmark plots.
- For **new** benchmark results record git commit SHA, command line, Conda export, solver/version/termination status, CPU/RAM/time, graph ID, number of edges, (k), seed, restarts and preprocessing.
- Do not describe a solver's `optimal_inaccurate` response as a certified optimum.
- Do not silently drop failed instances, use different SDP solutions to compare rounding methods, or compare unmatched compute budgets without disclosure.
- For all-corpus runs, use `maxkcut-sweep` as a **sparse heuristic
  baseline**, not `maxkcut --graphs ALL` (which would attempt many
  dense SDP solves). A five-restart, 20-sweep, soft 60-second-per-graph
  bounded pass is appropriate for initial exploration, not formal
  statistical significance. Results are resumable and retain every
  restart/partition. Do not conflate local-search cuts with GW/FJ
  or K-Means rounding over SDP Gram vectors.
- Use **one PR per coherent research task**. Preserve the old results when running new experiments, and label proposed variants distinctly.

## Build / test / documentation steps

```bash
conda env create -f environment.yml
conda activate maxkcut
python -m pytest -q
python -m maxkcut --graphs G11 --inspect-only
sphinx-build -b html docs docs/_build/html -W --keep-going
```

`--inspect-only` validates graph input and does **not** run an SDP. Avoid costly G-set SDPs in default tests. The Conda environment uses an editable installation (`pip: -e .`) for the `src/` layout.

**Do not introduce Ruff or impose Ruff as a required check.** Readability and tests take priority; regular Python style still applies.

## Cross-platform command examples

When responding to a user's terminal logs, identify their shell before providing copy/paste commands. **PowerShell does not use Bash backslash continuation**. For PowerShell, provide one-line commands or use a backtick as the last character on each continued line. Keep `docs/windows-powershell.md` up to date whenever CLI flags or benchmark commands change.

## Numerical hardware/accelerator policy

- Use `--hardware-info` before advising CPU/GPU flags; a GPU without a
  model/driver identification does not establish NVIDIA CUDA support.
- `--cpu-threads` limits threadpoolctl-recognized BLAS libraries and,
  when `--solver SDPA` is selected, passes `numThreads` to the native SDPA
  solver. Do not claim it parallelizes all SCS operations or guarantees that
  a native SDPA `bad_alloc` will be resolved. Windows commit limitations
  and solver internal allocations must be diagnosed separately.
- `--scs-cudss` is an explicitly requested **optional** SCS GPU linear-system
  backend; it requires a custom CUDA/cuDSS-linked SCS package. Do not
  auto-install CUDA, cuDSS or expensive GPU dependencies for regular users.
  Do not claim a GPU speedup until equivalent-fidelity SDP benchmarks exist.
- CPU-thread count and GPU mode are part of the cache identity; when timing
  backends use `--no-sdp-cache` and separate JSONL output names.
- Keep GPU-enabled convex SDP and nonconvex low-rank Burer-Monteiro methods
  separate, with different scientific labels and guarantees.

## Optional PyTorch CUDA low-rank research backend

- `src/maxkcut/lowrank.py` uses optional PyTorch with an explicit
  `cuda` or `cpu` device and **no silent CPU fallback**. It solves a
  rank-restricted, **nonconvex Max-Cut (k=2)** vector problem, **not**
  the full CVXPY/SCS SDP. It does not certify an SDP upper bound, and
  must NOT be used directly for k>2 without the Frieze-Jerrum
  pairwise constraints.
- `maxkcut-gpu` is its separate CLI. Use `--device cpu` for tiny tests;
  never initiate expensive GPU or full-G-set runs in automatic workflows.
- The GPU runs graph-times-factor sparse products and Adam updates, but
  existing thesis GW/K-Means rounding is CPU/NumPy after optimization.
  No dense n-by-n X must be constructed by this backend.
- Store one rank-r float32 factor, all optimization-start histories,
  signed graph weights and **every** rounded partition in archives.
  Distinct factor caches are keyed to input SHA256, optimizer settings,
  Torch/CUDA version and optimizer seed. `--rounding-seed` must not
  invalidate the factor cache.
- Report `GW_torchlowrank`, `K-Means2N_torchlowrank` and
  `K-MeansNM_torchlowrank` **separately** from the same names evaluated
  on full SDP vectors. Compare exact cut weights, runtime and device
  on identical graphs under disclosed budgets. Do not claim a speedup
  without measuring the actual RTX 4500 Ada GPU.
- Keep torch an **optional dependency**; ordinary environment, package
  imports, docs and small tests must not require a CUDA installation.
  PyTorch Windows CUDA wheels can be installed user-locally into a
  separate Conda environment; do not auto-install gigabytes of CUDA
  packages as part of the standard environment.

## Full convex SDP versus CUDA study

- The unchanged `maxkcut` CVXPY/SCS solver creates a full n-by-n
  convex PSD variable and runs the original three GW/K-Means rounders.
  Its primal SDP objective and `optimal_inaccurate` status are **not**
  proofs of optimality or certified dual upper bounds.
- `maxkcut-sdp-compare` is an **offline comparison and preflight tool**:
  it never launches a solver, checks normalized signed graph snapshots
  against canonical `data/Gxx.txt`, and marks missing full SDPs
  `NOT_RUN`. Preserve separate solver families and per-restart
  metrics, solver status, and actual solver wall-clock time.
- Seven previously excluded dissertation instances are G55, G56,
  G60, G61, G70, G77, G81. Inspect dimensions first with
  `--preflight-seven`. Do not launch a high-n dense CVXPY PSD
  experiment merely because one n-by-n matrix fits in system RAM.
  Large PSD cone eigenprojections and canonicalization can exceed
  available memory; retain the default full-SDP `--max-n 1000` guard.
- The CUDA low-rank approach is a separate **nonconvex** approximation,
  not a solved full convex SDP on those seven cases. Document
  actual limitations and partial completion rather than asserting
  the thesis's unsolved convex SDPs were resolved.

## Resumable G-set full convex SDP batch

- `maxkcut-sdp-batch` attempts the **original CVXPY/SCS full convex
  SDP**, one bounded subprocess per graph, with exact checksum-backed
  archive verification and persisted per-graph success, failure, timeout
  or size-skip. A completed CUDA low-rank feasible cut is *not*
  evidence of the convex SDP having been solved.
- Safe default graph cap is n <= 1000. Raising above 1000 requires
  `--allow-large`; above 3000 requires another
  `--acknowledge-huge-risk` because 64 GB Windows RAM may not
  accommodate dense PSD cone internals. Wall timeouts do not cap peak RAM.
- Large jobs are **never** launched automatically in GitHub Actions.
  CPU full-SDP cost can be orders of magnitude higher than low-rank CUDA
  cost. A batch selecting all 71 canonical graphs will report some as
  `skipped_size`, not fake success. Never remove these safety guards.
- Per-graph artifacts, original SDP numeric status, actual CPU duration,
  source graph SHA, all roundings and solver diagnostics must remain
  auditable. The offline comparison with CUDA requires normalized
  weighted graph identity.
- The user's existing confirmed G11 comparison: full SDP best rounded
  cut 546, CUDA low-rank strong best 536, canonical proven optimum 564;
  full SDP solver said `optimal` (not proof of integer Max-Cut optimum).

## Append-only CUDA result comparisons and no-solver recovery

- CUDA low-rank JSONL files may contain multiple independently archived
  attempts for the same graph. The study comparison **must never
  concatenate roundings across distinct runs** or silently select the
  maximum cut across budgets. When duplicates occur, choose the
  **latest completed independently verified archive** and record
  selected run ID/count/policy in output.
- The full SDP batch has `--compare-only`, which reads previously
  saved successful cases and CUDA JSONL and regenerates the comparison
  without ever invoking CVXPY/SCS or CUDA. A failed optional comparison
  does not invalidate previously verified full-SDP numerical results.
- The user's first n<=1000 full-SDP batch: 30 completed, 41 size
  skipped, 0 failed, 0 timed out, ~952.579 seconds. Optional
  comparison originally failed on duplicate append-only G1 CUDA
  runs; this does not imply SDP failure.

## Workflow authorization and scope

- **Never** launch a large graph SDP, numerical figure generation, or paper/PDF build as an automatic push/PR job. Heavy work requires `workflow_dispatch`, explicit operator selection and bounded inputs/resources. Lightweight tests/lint are allowed.
- Avoid compute surprises: default CLI guard `--max-n=1000`; for larger (n), require an explicit opt-in. Do not disable caps merely to make examples work.
- **The user's latest preference is to create and merge PRs automatically after appropriate validation, unless the user explicitly requests otherwise.** Do not bypass branch protection, force a merge, or claim CI succeeded when it did not. Never force-push, rewrite someone else's branch, delete user data, or modify unrelated projects.
- Do not claim tests ran unless they ran. If `cvxpy`, Sphinx or graph files are unavailable, report skipped/untested scopes.
- Do not add network calls or automatic downloads to module imports, tests or doc builds.
- Preserve backwards compatibility of `scripts/gset_benchmark.py` and `maxkcut` CLI, and document any deliberate breaking change.

## Pull request checklist

- [ ] New algorithm resides in `src/maxkcut/` with a clear API; CLI/script is thin.
- [ ] Tests cover smallest exact graph examples, signed edge weights, seeds, objective scoring and invalid inputs.
- [ ] Defaults cannot accidentally launch large SDPs or consume extensive GitHub Actions minutes.
- [ ] Notes identify source-derived vs new results and contain full reproducibility metadata.
- [ ] Sphinx pages/API updated for public functions and options.
- [ ] Existing G-set data, past notes and scripts remain accessible.
- [ ] State what was **actually run**, what passed, and what remains untested.
- [ ] PR raised against `main`; if the user has not opted out, merge after reviewing changed files and available checks.

## Recommended development flow

Read instructions → inspect the current branch/files → state the mathematical invariant being changed → create a feature branch → implement reusable module and test → run fast tests → update notes/docs → review diff for provenance and surprising compute → open PR → inspect checks and merge if permitted and the user has not opted out.

**For additional explanation and task templates**, see `docs/agent-guide.md`.


## Unlimited wall-time full convex SDP continuation (2026-10-25)

- `maxkcut-sdp-batch --no-wall-limit` explicitly disables both
  per-graph and global **wall-clock** timeouts while retaining
  the original **full convex SDP** under CPU CVXPY/SCS.
  Never conflate this with an unlimited SCS iteration budget;
  `--max-iters` remains a separate numerical termination condition.
- The first batch saved 30 complete canonical n<=1000 SDPs
  and 41 size-skipped graphs. Under the same output directory,
  changing ONLY execution time limits or the max-n safety gate
  permits verified resume; the original solver parameters, input
  checksum, archived partitions and rounding settings must remain
  identical. Record each invocation's execution policy without
  rewriting prior provenance.
- For n>1000 explicit `--allow-large` is still mandatory;
  for n>3000 `--acknowledge-huge-risk` is also required.
  No timeout is NOT a RAM limit; massive PSD cone eigendecompositions
  can exhaust the user's 64 GB Windows memory or crash the system.
  Prefer staged n<=2000 then n<=3000, and individually inspected
  large SDP attempts. Never automatically launch >3000 PSD cones.


## Read-only full SDP batch progress (2026-10-26)

- `maxkcut-sdp-batch --status` and `--watch-progress` may inspect
  per-graph JSON statuses, latest solver log update time and SCS
  convergence trace without starting ANY new numerical computation.
  A `started` record is not proof of process liveness after a hard crash.
- `--solver-progress` is a logging-only execution policy that
  forwards the original CLI's `--verbose` flag to **new** SCS child
  processes; old complete graphs remain verified/resumable under the
  same numerical settings. Do not silently change `--max-iters`,
  tolerances, seed, restarts, CPU threads or convex solver.
- Never present SCS iteration index divided by the iteration cap
  as true completion percentage or predict remaining wall-clock time
  from it. Primal/dual residual and duality gap are diagnostic
  convergence measures, not integer Max-Cut proof.
- No retroactive introspection of native SCS solver internals and
  no SCS iteration checkpointing are claimed. Verbose logs may buffer
  for long periods during eigendecompositions, so stale log timestamps
  are not proof of a freeze.


## RTX 4080 SUPER G11 GPU full convex SDP precision benchmark

- `src/maxkcut/gpu_full_sdp.py` implements full n×n
  PSD-projection ADMM on the **original convex k=2 Max-Cut SDP**.
  It does NOT introduce a low-rank approximation and is **not**
  SCS's conic solver compiled with GPU support.
- `src/maxkcut/precision_study.py` runs CPU SCS/SDPA
  float64 and GPU full-rank PSD-ADMM float32/float64 in
  isolated subprocesses on G11, plus standalone CPU/GPU
  eigendecomposition comparisons. Preserve all failed cases,
  numerical convergence residuals and all rounding trial scores.
- Report full convex SDP solve time separately from eig
  microbenchmark kernel time. Never call a numerical primal
  a certified upper bound. Do not claim float32 gives identical
  numerical SDP matrices or that an unconverged ADMM run is optimal.
- The 4080 SUPER + 128GB VM is selected for this small study;
  4500 Ada + 64GB is a potential 24GB VRAM alternative for
  larger GPU matrices. Neither is guaranteed to accelerate FP64.
- Check `tests/test_precision_psd_benchmark.py` and
  `docs/g11-precision-gpu-psd-sdpa.md`.
- Raw `reports/gset/precision-psd-benchmark/` remains gitignored;
  sanitized results, logs and all restart cuts go to
  `results/gset/precision-psd-benchmark/` and must be
  explicitly committed/pushed from the VM.

## GitHub publication of independently verified SDP results

- `maxkcut-sdp-publish` reads saved cases/archives from ignored
  `reports/` and constructs public, deterministic, sanitized
  `results/gset/full-sdp/` Markdown/CSV snapshots. This **never**
  launches a numerical SDP or CUDA optimizer. Do not publish raw
  Gram caches, dense matrices, solver logs, local absolute paths,
  personal account identifiers or secret data.
- The publisher must independently verify each claimed completed
  SDP's signed weighted graph SHA, method partitions and all rounding
  cuts using the existing archive validator before publishing any
  feasible cut. Incomplete/started records are not successes.
- Publish method distributions and full rounding trial scores,
  not just best cuts; preserve solver status (including
  `optimal_inaccurate`), seed, solver/BLAS settings, Git SHA and
  graph identity metadata. Do not present primal SDP scores as
  mathematically certified upper bounds or numerical solver optimal
  status as integer Max-Cut proof.
- Git operations are explicit: `--push` requires the checked-out
  `main` branch, stages only the known public result snapshot,
  never force-pushes or auto-pulls, and no-op commits when results
  have not changed. `--watch-seconds` runs synchronously in a
  second user terminal and can be stopped with Ctrl+C without
  disturbing the solver. It is not an asynchronous ChatGPT job.
- Documents: `docs/full-sdp-publication.md`; tests:
  `tests/test_sdp_publish.py`. No heavy solver calculation belongs
  in publish/test workflows.

## G81 original full convex SDP on ephemeral 128GB Linux VM

- The canonical final graph G81 has n=20,000, m=40,000.
  Preserve the **original convex CVXPY/SCS SDP** for research; never
  silently substitute the separate low-rank nonconvex CUDA method.
- `src/maxkcut/g81_vm.py` with thin `scripts/run_g81_vm.py` runs only G81 with the G-set text dataset,
  eps=1e-3, max_iters=3000, seed=2026, 20 restarts per rounding
  method, and a configurable BLAS thread count (default 16).
  No wall timeout implies neither a RAM guarantee nor convergence.
- A 128GB VM may still exhaust memory while canonicalizing a 20k
  dense PSD cone or take extremely long for PSD eigenprojections.
  Store precise failure diagnostics; no fabricated cut or completion.
- Every 15 minutes the **local VM** (not this chat) creates/pushes
  sanitized file/solver-log checkpoints into
  `results/gset/g81-128gb-vm/`, not into the pre-existing Windows
  study `results/gset/full-sdp/`. Original `reports/` remains ignored.
- On success, independently rescore all archived method partitions
  and publish compact original graph and bitpacked partition NPZ,
  sanitized manifest, full method summary and all rounding trials.
  Do not Git-push huge raw SDP matrices. No original signed graph
  or partitions must be invented or discarded.
- **Do not conflate diagnostic Git snapshots with genuine solver
  iteration checkpoints.** Current SCS/CVXPY pipeline does NOT
  serialize/restore its x/y/s or resume numerical iterations after
  VM teardown. True warm-start state storage is future engineering,
  potentially multi-GB and unsuitable for ordinary Git.
- Git commits/pushes target only dedicated G81 path; never force
  push/pull/rebase during a running solver. On push failures
  preserve local commit and report issue; on VM teardown only
  previously pushed GitHub data are guaranteed to survive.
- Tests: `tests/test_g81_vm_runner.py`; VM setup documentation:
  `docs/g81-128gb-vm.md`.


## G81 direct AMD failure and Windows/indirect fallback (2026-10-26)

- The first 128GB Windows VM G81 CVXPY/SCS 3.3.1 full convex SDP
  successfully compiled (about 436 seconds) but failed before the
  first SCS iteration: `AMD permutatation error`,
  `ERROR: init_lin_sys_work failure`,
  `ValueError: ScsWork allocation error!`.
  **No valid SDP solve or rounded cut was produced** (case status
  `failed`, elapsed 553.47s). GitHub checkpoints were published.
- Do not misdiagnose this as evidence of unavailable virtual memory:
  initialization error can reflect QDLDL ordering/index/factorization
  resource limits. 128GB is not automatically sufficient.
- The initial VM runner assumed Linux, explaining empty `system_memory`
  in checkpoints on Windows. It now calls native Windows system memory
  APIs when `/proc/meminfo` is unavailable.
- `python scripts/run_g81_vm.py --scs-indirect` uses original
  CVXPY/SCS full **convex** SDP with iterative CG linear-system solves,
  not the CUDA low-rank method. It uses separate original data
  `reports/gset/g81-vm-128gb-indirect/` and public results
  `results/gset/g81-128gb-vm-indirect/`, preserving the original
  QDLDL failure evidence, solver settings, artifacts and Git history.
  This avoids numerical-config conflicts, but does not guarantee
  memory capacity, convergence or an SCS-state checkpoint.
- Tests cover indirect flag propagation and path isolation.
  User-local test execution and numerical feasibility still required.


## 2026-10-27 Windows native DLL and atomic checkpoint regression

- A real RTX 4080 SUPER Windows 11 VM successfully loaded PyTorch
  2.11.0+cu128 in a **standalone process**, but importing torch
  late during pytest (after other scientific libraries) failed
  `WinError 127 torch/lib/shm.dll`. Root DLL conflict remains
  unconfirmed. **Do not** misdiagnose it as CUDA unavailable or
  suppress numerical tests as skips.
- GPU and `cpu-eigh64` precision benchmark workers must execute
  in **fresh Python subprocesses that import torch first**, before
  `maxkcut`/SciPy/CVXPY. Unit/GPU smoke tests are also executed
  in subprocesses to avoid pytest native DLL loading order.
- One Windows archive manifest test failed with `WinError 5`
  on `os.replace`. Use `src/maxkcut/atomic_fs.py` to retry only
  bounded transient Windows sharing/access errors, **never**
  overwrite a destination non-atomically or erase a previous valid
  manifest on failure.
- Verify fixes via full `python -m pytest -q` on the actual
  Windows VM. The patch was developed in GitHub without running
  native Windows CUDA and does not claim measured GPU results.
  Preserve test logs and backend failure diagnostics in GitHub
  rather than hiding errors.


## 2026-10-27: adaptive penalty for full PSD-projection GPU ADMM

- A **new experimental** `adaptive_rho` mode uses residual balancing:
  increase rho if primal > mu * dual; decrease rho if dual > mu *
  primal, bounded by explicit rho_min/max. The scaled dual must always
  be rescaled `U <- (rho_old/rho_new)*U` to keep unscaled dual
  `Y=rho U` invariant. Test convergence **before** adapting.
- Fixed-rho mode is the default and unchanged. Numerical
  backend labels `gpu-admm32`, `gpu-admm64` remain fixed,
  `gpu-admm32-adaptive` and `gpu-admm64-adaptive` enable
  adaptive schedule explicitly. Never silently replace the fixed
  experimental baseline or mix results across distinct settings.
- Controlled four-backend G11 study reuses identical graph hash,
  initial rho=1, 3000 max iterations, abs eps=1e-5,
  rel eps=1e-4, seeds/restarts and hardware.
  Public `results/gset/g11-adaptive-rho-strict/` stores all
  roundings, errors, rho events/values/history, residuals,
  PSD defects, hardware, objective and timing. The VM must run
  tests and publish results to GitHub via opt-in `--push`.
- The user's previous strict fixed-rho G11 GPU runs reached
  iteration 3000 without strict residual convergence.
  Do not assert adaptive mode is faster or more accurate until
  independent measured results show this. Compare time only at
  comparable convergence/accuracy. See
  `docs/g11-adaptive-rho-gpu-admm.md`,
  `tests/test_adaptive_rho.py` and
  `tests/_precision_torch_worker.py`.


## 2026-10-27 G77 14k GPU full SDP safe preflight

- G77 (14,000 vertices, 28,000 edges) is the **second largest by n**
  checked-in G-set graph, after G81 (20,000 / 40,000).
  A full-rank 14k PSD eigendecomposition may exhaust the
  RTX 4080 SUPER's 16GB VRAM or trigger Windows WDDM timeout,
  despite 128GB system RAM.
- Before any 10+ iteration experiment, run **one** original
  convex SDP GPU eigenprojection with
  `--admm-iters 1 --skip-rounding` and a time budget.
- `--skip-rounding` intentionally bypasses *extra* CPU 14k
  PSD eigendecomposition and randomized GW/kmeans rounding.
  **No** cut scores, PSD eigenverification or claim of
  convergence are produced by this solver-only feasibility probe.
  The original full-matrix GPU PSD projection **still runs**.
- Record GPU allocation, objective (uncertified), solver status,
  graph checksum, exceptions and sanitized logs under the
  distinct tracked `results/gset/g77-gpu-full-psd-1iter/`
  folder. Use `--push` to checkpoint after the case finishes.
  Never overwrite G11, G81 or prior results.
- A successful probe is **not evidence** that 3000 iterations
  are feasible; inspect resource use before trying the
  separately published 10-iteration diagnostic.
  See `docs/g77-full-convex-gpu-preflight-windows.md`
  and `tests/test_g77_gpu_preflight.py`.


## experiment002 — EVA factor reuse and paper reproduction

- New, separate `maxkcut-eva` CPU NumPy/SciPy backend reproduces the
  sequential greedy unit-vector coordinate update of Gonzalez-Torres
  et al. (2026), *Results in Control and Optimization* 24, 100759;
  official Apache-2.0 MATLAB implementation: https://github.com/b3r8/EVA.
- **Do not label** EVA's factorized nonconvex iterative solution a
  certified full convex SDP optimum, even when `p=ceil(sqrt(2(n+1)))`
  or an angular convergence tolerance is reached. Record the actual rank,
  signed continuous objective, graph SHA, stopping status, and provenance.
- The MATLAB prototype saves objective/time but **not** the final factor;
  our solver saves the entire `n x p` vector factor, RNG, and settings
  every 25 sweeps by default, with optional authenticated Git push each
  configured multiple of the checkpoint interval.
- Preserve all 20 GW, 20 K-Means2N and 20 K-MeansNM rounded partitions
  using `archive.py`, their actual signed graph cut scores, objective
  traces and source graph snapshots. Compare to convex SCS **only after
  graph SHA matches** and do not interpret different factors as a pure
  rounding-method comparison.
- Work only in the independent `experiment002-eva-factor-reproduction`
  branch; no unapproved merging of experiment001 or experiment002.
- See `docs/eva-reproduction.md`,
  `notes/experiments/experiment002-eva-reproduction.md`, and
  `tests/test_eva.py` before running real workloads on Windows.


## experiment002 — Full canonical G-set EVA sweep and SCS comparisons

- `maxkcut-eva --graphs ALL --max-n 20000 --continue-on-error` selects
  all 71 checked-in canonical G-set text files, not only the 67 graph
  subset used in EVA's published evaluation. Keep numerical cases
  strictly sequential and preserve the actual selected input SHA256.
- EVA directly optimizes a **nonconvex vector factorization** of the
  $k=2$ convex SDP relaxation; do not conflate an EVA converged
  approximate KKT solution with a certified full convex SDP optimizer.
- Reuse persisted EVA factor checkpoints and verify saved entire rounded
  partitions before marking completed graphs skipped; preserve failure
  diagnostics, all 60 partitions and every sweep's objective log.
- The multi-SCS comparison option `--convex-dir folder1 folder2`
  chooses the first completed, graph-matched and archive-verified case
  in stated order. No cherry-picking between SCS case archives, no
  fabricated G63/G77 SDP result; an interrupted SCS run is unavailable.
- `summary.csv` under tracked `results/gset/experiment002-eva/`
  is refreshed per graph and distinguishes EVA vectors from exact
  weighted cuts, numerical full-SDP primal objectives and best rounding
  distributions. Push only from the designated experiment branch, never
  silently merge the draft PR.


## 2026-10-27: reusable EVA factors, append-only rounding

- Never rerun EVA simply to change `--restarts`; `maxkcut-eva-round`
  reuses the existing complete factor and independently checks graph,
  SHA256, dimensions and optimizer metadata.
- Preserve original 20×3 archived partitions. Additional starts
  (e.g. `--start-restart 20 --restarts 80`) go to separate,
  nonoverwriting bit-packed archives. Refuse overlaps, and verify
  saved archives before skipping a repeated command.
- Preserve the *exact* factor used by each rounding campaign with an
  immutable SHA256-named factor snapshot. Changing the factor's
  checksum starts a separate study and never rewrites older results.
- New named rounders can extend
  `src/maxkcut/eva_rounding_cli.py::_round_one`. Existing GW and
  k-means randomized seed schedule must remain stable; apply new
  local search with a separate RNG stream and score signed edges
  with `objective.cut_weight`.
- Publish factors, all trial scores, all partitions and failure
  diagnostics under tracked `results/gset/experiment002-eva/` with
  user-opted `--push --push-branch experiment002-eva-factor-reproduction`.
- See `docs/eva-reproduction.md` and
  `tests/test_eva_rounding.py`. Do not assert experimental results
  without actually running the workflow on user hardware.


## Experiment005: exact geometric MST rounding

- For each saved, verified EVA factor of shape n-by-p, construct an
  **exact complete-graph MST in its original p-dimensional ambient
  embedding** for L1, Euclidean L2 and L-infinity. No PCA, feature
  truncation, low-dimensional projection or kNN graph approximation.
- Remove exactly ONE longest MST edge, obtaining two connected
  components, and score the resulting Max-Cut on original signed G-set
  edges. The metric MST must NOT use the original signed adjacency as
  distances. Each fixed-factor/metric run is deterministic, so never
  claim independent random restarts or compare one MST result to
  best-of-1000 randomized cuts without identifying the budget difference.
- Store the full tree parents/edge lengths, graph/partition archive,
  immutable factor snapshot, raw scores, timings, two component sizes,
  source graph and factor SHA256, and failures under a new experiment005
  tree. Re-run must independently verify and skip completed methods.
- The exact Numba Prim approach costs O(n^2*p) time with O(n*p)
  factor memory; high-n runs are manual and require explicit --max-n.
  Manual experiment005 guide: notes/experiments/experiment005-eva-mst.md.


## Experiment006: what is the center MST edge?

- The tree `center` is not a unique MST edge. Experiment006 compares
  (1) experiment005 longest geometric edge, (2) balanced split maximizing
  s(n-s), (3) edge containing the **weighted tree diameter midpoint**,
  and (4) edge maximizing the original signed Max-Cut over all n-1
  tree-edge splits. Only (4) uses original graph weights to SELECT an edge;
  it must be labeled score-informed, not geometric center.
- Reuse the **same exact full-p ambient EVA MST** for all edge criteria,
  without PCA, and persist all variants as separate exact partition
  archives with source factor/graph SHA256. Do not rerun the EVA optimizer.
- Fast score of every tree-edge cut: sum original signed weight on the
  unique MST path for every original graph edge, using LCA and tree
  differences O((n+m)log n). Compare against independently rescored
  bit-packed partitions. No random MST restarts; report component sizes.
- See notes/experiments/experiment006-eva-mst-central-edge.md; large
  experiments remain manual and require explicit --max-n, one final push.


## Experiment009: multiple original-space MST edges + binary Max-Cut

- Starting from **verified saved exact MSTs** in the full EVA ambient
  space, remove q longest tree edges (tie-break child index). A forest
  with q+1 components is NOT a Max-k-Cut for k=q+1; contract the
  ORIGINAL signed G-set graph onto the components and optimize a
  **binary** cut there. Then refine original individual vertex labels.
- `src/maxkcut/eva_mst_multicut.py` is the reusable algorithm;
  `eva_mst_multicut_cli.py` is archive/CLI handling; corresponding
  tests and experiment notes are mandatory. No PCA or EVA re-solve.
- The contracted signed graph must preserve the actual weighted graph
  cut for ANY assignment constant on forest components. Include the
  preceding best coarse labeling as a valid nested warm start when q
  increases, ensuring best coarse cuts cannot decline. Vertex-level
  refined cuts cannot decrease relative to their own starting cut,
  but may vary nonmonotonically across q.
- Save EVERY coarse trial partition plus the final refined partition,
  independent verifier results, graph/factor/tree checksums, q settings,
  seeds, signed objective before/after, failures, and one end-of-batch
  Git push. Do not conflate random component restart budgets with the
  deterministic fixed MST construction. Compare against the user's
  G63 K-MeansNM-Flip best feasible score 26,682, not a certified optimum.
- See notes/experiments/experiment009-mst-multiedge.md for the manual
  Windows PowerShell reproduction protocol and comparison caveats.


## Experiment010: KL-style and Tabu optimization of saved K-MeansNM-Flip cuts

- Source only the independently verified bit-packed experiment008
  partition archives (same selected K-MeansNM-Flip starts for BOTH
  methods); verify source graph SHA256/factor SHA256, partition SHA256,
  original cut weights and uniqueness of restart indices. Never rerun
  EVA or MST or generate a new rounding sample for this experiment.
- `src/maxkcut/eva_escape.py` includes signed sparse Numba KL-style
  positive-prefix gain sequences and best-so-far aspiration Tabu. The
  KL variant is **not** classical balanced pair-swap KL. Both allow
  temporary worsening moves but return cuts whose original-graph
  weighted value is >= the exact archived source start. A heuristic
  improvement is not a certified Max-Cut optimum.
- `src/maxkcut/eva_escape_cli.py` runs the two algorithms concurrently
  in independent Windows-safe processes using deterministic per-restart
  seeds. Save all per-trial inputs, before/after scores, diagnostics,
  binary partitions and source hashes in independently verified,
  resumable per-chunk archives. Ensure source branch results have been
  committed/pushed before switching to implementation branch.
- Record paired score improvements, best/median/mean/std, runtime and
  fixed search budgets. Clearly distinguish the observed G63 target
  **26,682** from a proven optimum and avoid generalizing from one
  benchmark. See notes/experiments/experiment010-kmeans-kl-tabu.md.


## Experiment011: intensive KL elite search (target G63 27,047)

- G63 user-measured experiment010 KL cut is 26,886, Tabu 26,688;
  experiment008 K-MeansNM-Flip baseline is 26,682. Target 27,047
  is NOT a proven optimum; all must be independently checked on
  original signed weighted graph with verified saved partitions.
- Start from archived experiment010 KL final labels (NOT EVA, MST or
  newly re-rounded factors). Verify factor, graph, source archive,
  partition checksum, original weighted cut and unique restart index.
- Algorithms in eva_elite_search.py: ILS-KL variable perturbations,
  complement-aligned EliteMix-KL recombination, adaptive Tabu-KL.
  Fast indexed-heap Numba KL should reproduce the original full-scan
  signed gain sequence and best improving prefix for identical seeds.
- Windows-safe ProcessPoolExecutor uses deterministic per-episode
  seeds and checkpointed independently verified partition archives,
  complete cycle traces, per-settings summary and failure logs.
- Always commit/push results from active VM before branch changes;
  never substitute a guessed G63 score for actual verified results.
  See notes/experiments/experiment011-kl-elite-search.md.


## Experiment012 — objective-aware K-MeansNM rounding then KL

- Reproduce the initial K-MeansNM rounder's seed and Lloyd center
  trajectory using the same original full-dimensional saved EVA factor.
  Optimize the original **signed weighted Max-Cut**, not cluster
  inertia, by exhaustive O(n log n+m) sweep of threshold partitions
  for each candidate hyperplane direction (ties move together).
  Optimize direction by a heuristic, not an alleged exact proof.
- On the same archived experiment008 restart, compare the old saved
  KMeansNMFlipInput, improved CutAwarePreKL, direct KMeansNMFlipKL
  (experiment010 KL seed matched), and CutAwareKMeansKL. Do not imply
  that an unrefined threshold cut dominates a previously flip-refined
  baseline. Check all four partitions on original signed graph.
- Require exact source factor and graph SHA256 and independent archive
  verification. No EVA reruns, PCA, or MST. Preserve 1,000 source
  partitions, emit per-chunk packed binary partitions, trials,
  checkpoint verification and one end-of-batch opt-in Git push.
- Source: src/maxkcut/eva_cutaware_kmeans.py and companion CLI.
  Correctness tests: tests/test_eva_cutaware_kmeans.py.
  Research notes: notes/experiments/experiment012-cut-aware-kmeans-kl.md.
  Numerical G63 objective target 27,047 is NOT a certificate;
  earlier best verified by user is 26,886 (KL).


## Experiment013 — full EVA rounding/refinement grid

- EVA input has already been optimized; DO NOT rerun SDP/EVA, redo MST
  or truncate the saved original EVA dimensions. Reuse verified
  experiment003 factors and 1,000 experiment008 bit-packed
  K-MeansNM-Flip source partitions, checking original weighted graph,
  graph/factor/source-partition SHA256, and source restart indices.
- configs/experiment013-grid.json is source of truth for method and
  hyperparameter families. Expand into unique deterministic
  fingerprinted pipeline configurations. Compare identical paired
  restart IDs in every configuration; avoid mixing scores from
  different budgets, code versions, sources, or random seed schedules.
- Score original signed weighted Max-Cut at EACH stage, preserving
  four full binary labels in independently verifiable graph archives:
  Round, Flip, KL, Final. The Flip/KL/ILS refinements must never
  worsen their own previous stage, but alternative rounding need not
  beat an already flip-improved K-MeansNM source cut.
- Runner: src/maxkcut/eva_pipeline_grid_cli.py, method utilities:
  eva_pipeline_grid.py. Test signed objectives, seeded historical
  experiment010 KL reproduction, Windows parallel archive/resume,
  top-k promotion: tests/test_eva_pipeline_grid.py.
- Execute 43 configs x top-40 selected starts, promote top 8 to 200,
  top 3 to all 1,000, with identical chunk size and settings so
  completed chunks are verified and skipped. Save source code,
  experiment JSON, trials, archives, summary/leaderboard, and logs
  in GitHub. Numerical target 27,047 is NOT a certified optimum.
  See notes/experiments/experiment013-eva-pipeline-grid.md.

## Experiment015 — directly optimize rounding vector r, not EVA matrix Y

- Keep original signed weighted G-set graph AND original full-dimensional
  EVA factor Y exactly frozen. User asked to optimize the ROUNDING
  decision r, rejecting another optimization of Y or K-means.
  G63 best user-observed feasible cut 26,917, target 27,047, gap 130.
- Exact method: on a great semicircle r(theta)=cos(theta)r+sin(theta)v,
  sort the sign-change angles for Y rows and maintain signed
  original-graph edge gains, processing tied crossings together.
  Each sweep is exact on its ONE arc but not globally on the sphere.
- ES-SGA: antithetic Gaussian-smoothed HARD Max-Cut estimator,
  E[(C(r+h eps)-C(r-h eps))*eps]/(2h), project stochastic gradient,
  Adam step, unit normal. It optimizes F_h=E[C(r+h eps)] and retains
  best REALIZED actual signed cut from probes and iterates.
- Soft-SGA: separate signed-edge minibatch logistic surrogate
  E[cut] = sum w_ij(p_i+p_j-2p_i*p_j). Its gradient is NOT the
  gradient of ordinary GW, but minibatch SGD is unbiased for this
  stated DIFFERENT Bernoulli surrogate. Again retain best HARD cut.
- Hybrid methods apply exact sweeps AFTER stochastic search; always
  compare same original FJ_EVA hyperplane seed and paired old/new KL
  repetitions, original graph cut and archive verification.
- Save all source/optimized 119-dim r vectors, complete real
  binary raw and KL partitions, traces, settings and original factor
  SHA256, tests, docs and results to GitHub (repo-first).
  No new EVA solve, SDP, PCA, MST or K-means.
  Relevant code: src/maxkcut/eva_direct_rounding.py,
  src/maxkcut/eva_rounding_sga.py,
  src/maxkcut/eva_direct_rounding_cli.py;
  tests/test_eva_direct_rounding.py and
  notes/experiments/experiment015-direct-hyperplane-cut.md.

## Experiment016 — variational soft spherical EM + Bernoulli CEM/Gibbs

- Reuse original signed weighted graph and completed immutable EVA
  factor G63 n=7000 p=119; no SDP, original EVA solve, PCA or
  K-Means hard centroid updates.
- Soft EM is an alternating variational mean-field optimization with
  one explicit objective: independent Bernoulli expected signed cut +
  kappa times spherical centroid alignment + temperature times
  Shannon entropy. At fixed temperature, audit damped synchronous
  Bernoulli updates for monotonicity; update centroid directions by
  normalized probability-weighted EVA vector sums.
- Study two seeded starts: random perturbed global sphere mean (with
  zero-mean fallback), and verified experiment013 binary elite (best
  reported 26917) encoded as soft probabilities. Archive and
  independently rescore any source elite prior to use. The original
  graph/factor/case SHA and duplicate-complement checks are vital.
- Compare EM+KL, EM+CEM, EM+Gibbs, EM+CEM+KL. CEM uses independent
  Bernoulli elite quantiles with global complement alignment,
  entropy floor/injection and best hard signed cut retention.
  Gibbs conditional flip probabilities use exact gain
  Δ_i=s_i Σ_j w_ij s_j at annealed temperature T; audit incremental
  gains by original-graph full rescoring. KL is a final control.
- Output source/EMHard/candidate/final binary partitions, full float64
  EM and learned Bernoulli probabilities, algorithm traces, source
  factor snapshot, original signed graph SHA, result JSON/CSV,
  validated resumes, tests, docs, and Git commits.
- Code: eva_soft_em_bernoulli.py, eva_soft_em_bernoulli_cli.py;
  tests/test_eva_soft_em_bernoulli.py; research notes:
  notes/experiments/experiment016-soft-em-bernoulli.md.
- Best observed G63 26,917; goal 27,047 (130 difference), not
  a certified upper bound. Only independent original-graph hard
  cut improvements count, not expected soft cut scores.

## Experiment017 — 4/6/8/10 spherical KMeansNM groups then exact 2-cut merge

- User hypothesis: two-antipodal-center K-MeansNM converges too
  early; allow k=4,6,8,10 initial antipodal PAIRS, then
  standard independent spherical Lloyd center updates. Add
  independent random centers as an optional control.
- Freeze the exact completed 7000x119 EVA G63 factor and original
  signed weighted G-set graph; no EVA/SDP/PCA rerun.
- Group-to-binary conversion is a real optimization problem:
  aggregate ORIGINAL signed edges into W_ab, evaluate ALL
  2^(k-1) bit masks with group 0 fixed to side 0, retain top
  distinct original graph binary cuts over EVERY Lloyd iteration.
  k=10 has 511 nontrivial group merges; don't report k-way
  cut (not relevant for the binary G63 objective).
- Refine each retained coarse partition independently using
  generalized indexed-heap KL. Best refined source may not
  be highest raw cut; preserve separately Raw, BeforeKL,
  AfterKL, CandidatesRaw, CandidatesKL actual binary graphs.
- Preserve ALL winning/top-group k-way assignments and integer
  merge masks, exact SHA source factor snapshot, graph checksum,
  signed original-edge cut scores, random seed/restart,
  trajectories, compressed partition archives, resume cache and
  JSON/CSV ranked summary. Commit/push all results into Git.
- k2 paired with top_merges=1 and matching RNG/max_iter
  reproduces original K-MeansNM binary labels; regression test
  must confirm exact labels/iteration count on toy graphs.
- Code: src/maxkcut/eva_multigroup_kmeans.py,
  src/maxkcut/eva_multigroup_kmeans_cli.py,
  tests/test_eva_multigroup_kmeans.py and
  notes/experiments/experiment017-multigroup-kmeans-coarsening.md.
- User-reported best 26,917; target 27,047 (130 points,
  not a certified optimum). Do not claim a new numerical G63
  best before independently verified real Windows run.

## Experiment018 — alternative KMeansNM initializations

- Keep the original G63 EVA factor and original signed graph frozen.
- Existing antipodal k2 Gaussian initialization MUST reproduce old
  KMeansNM exactly with paired SeedSequence.
- Compare random independent, sample-antipodal, sample-pair,
  farthest-pair, spherical kmeans++, mean-perturb, leading
  PCA-antipodal (+ random jitter), gw-screen16 on same restarts,
  fixed Lloyd budgets, identical generalized KL passes.
- Declare extra cost of gw-screen16: 16 signed cut evaluations
  BEFORE Lloyd. PCA needs an eigendecomposition.
- Reuse independently verified parallel group-coarsening archiver
  at k=2, retaining all original-signed-graph cut partitions and
  per-iteration trajectories, immutable EVA source fingerprint.
- GitHub Actions on Windows self-hosted runner PCAG103A-13,
  workflow .github/workflows/experiment018-self-hosted.yml.
- Docs: notes/experiments/experiment018-kmeans-initializations.md,
  code: eva_kmeans_initializers.py, eva_kmeans_init_cli.py,
  tests/test_eva_kmeans_initializers.py.
- Benchmark 26,917 best KMeansNM-Flip+KL+ILS vs all actual scores;
  target 27,047 unverified.

## Experiment019 — apples-to-apples full KMeansNM initialization pipeline

- Same original full G63 EVA factor, signed original weighted graph,
  paired restart IDs 0–49 across ALL nine Experiment018 initializers.
- Full pipeline: KMeansNM k2 spherical Lloyd 100 max, keep best
  raw hard cut; original 20-sweep positive flip search; indexed
  generalized KL 30 passes; 80-cycle ILS-KL with 8 inner KL passes,
  kicks [8,16,32,64], temperature 12.
- Seeds exactly match experiment013 pipeline for Flip/KL/ILS:
  [seed,graph,restart,1313], [seed,graph,restart,101],
  [seed,graph,restart,1401]. KMeansNM raw uses
  [seed,graph,2,restart,0] (k2 original), others get stream 1
  per Experiment018, to avoid method-label effects in postprocessing.
- Keep and verify independently all signed binary Round/Flip/KL/Final
  partitions in the archive; detailed per-restart ILS trace,
  immutable source factor SHA, stable hashed configurations,
  idempotent verified restarts, ledger CSV and ranked JSON.
- Unit regression compares all four stages bit-for-bit with
  eva_pipeline_grid.evaluate_pipeline paired original flow.
- User-reported 26917 was obtained with the full prior pipeline
  and is the benchmark; target 27047 is NOT a certified optimum.
- Self-hosted runner workflow experiment019-self-hosted.yml
  uses Windows Conda maxkcut; if CI fails, inspect logs,
  fix and rerun rather than telling user to manually repeat.
- Files: src/maxkcut/eva_kmeans_init_full_cli.py,
  tests/test_eva_kmeans_init_full.py,
  notes/experiments/experiment019-kmeans-init-full-pipeline.md.


## Experiment020 — completed all saved-EVA G-set initialization comparison (2026-10-29)

- Canonical final interpretation and agent handoff: `notes/experiments/experiment020-all-gset-paired-inits.md`. Read alongside Experiment019's note and the source/test files **before** proposing further initialization experiments.
- GitHub Actions recovery run **40826652014** succeeded. Experiment020 reports **68 completed graph cases, 9 initializers × 50 matched restart IDs, 30,600 exact signed binary cut runs, 0 incomplete eligible factors**; 67 newly computed graph cases plus the already verified G63 Experiment019 reuse. G60/G61/G62 lack completed matching EVA and were excluded, not synthesized.
- Statistical source of truth: `results/gset/experiment020-all-gset-paired-inits/statistics/{report.json,coverage.csv,all_runs.csv,per_instance_methods.csv,paired_vs_original_kmeansnm.csv}`. Preserve original signed graphs/factor hashes, compressed partitions, seeds and per-stage optimization traces. Do not rerun EVA to reformat results.
- The nine-method **best-of-nine** score exceeds the paired K-MeansNM **best-of-50** on 55/68 eligible graphs (ties on 13). This is an unequal-budget portfolio comparison, not evidence of individual method superiority.
- **G63:** best Experiment019/020 result 26,906 (farthest-pair); historical feasible record 26,917; exploratory target 27,047 unverified. **G11** achieved 564 with the independent initializer on the canonical graph; match the original graph identity before calling this the independently proven optimum.
- On average across graph-specific paired **mean** differences, nearly all alternative initializers are slightly below the original control. `gw-screen16` has +0.119 unnormalized cut units on average but also 16 extra screening cut evaluations per restart; its graph-normalized average effect is approximately -0.0032%. Do not claim robust dominance or a new approximation guarantee.
- **G63-only historical target defect:** Experiment019's labels 26,917/27,047 were initially copied into other Experiment020 graph-specific `summary.csv` and `leaderboard.json`. The Experiment020 aggregator now performs a **metadata-only repair** on completed non-G63 graphs: it strips misleading gap/reference fields, preserves all actual cuts and partitions, and keeps the legacy `27047` as an explicitly labeled configuration value. This correction must be committed on the experiment branch; it does **not** justify numerical reruns.
- Windows concurrent atomic publication race was repaired by deferring summaries until after all workers complete. Continue using 32 processes only for **missing** verified graph runs; a completed graph must never be recomputed merely to regenerate statistics.
- PR #50 remains separate from main until user-authorized merge. Experiment021 adds only the previously missing G60/G61/G62 sources without mutating this Experiment020 record. Any new independent method or equal-budget study must be **Experiment022** or later.

## Experiment021 — complete canonical 71-instance G-set (2026-10-29)

- **Verified complete:** successful Windows Actions run **40831249367**; 71/71 canonical G-set instances, **31,950** complete saved searches (nine methods × 50 matched restarts per graph), and zero missing EVA factors or incomplete search cases.
- Experiment021 is an **append-only extension** of Experiment020. Existing 68 graphs/30,600 runs remain in Experiment019/020; only **G60, G61, G62** were solved anew with the sequential Numba EVA backend (7,000 vertices each), then each had 450 additional full Flip→KL→ILS searches with 32 workers. New total: 1,350 searches.
- Persistent source of truth: `notes/experiments/experiment021-complete-71-gset.md` and `results/gset/experiment021-complete-71-gset/{inventory.json,statistics/}`, plus `G60/G61/G62` original signed graph cases, EVA factor checkpoints, complete saved partitions and per-restart traces. The CLI `src/maxkcut/eva_full_gset_completion_cli.py` builds an immutable cross-experiment inventory and refuses to claim success unless every graph, factor, method and restart is present.
- Verified new best cuts: **G60=14,124** (sample-antipodal), **G61=5,721** (independent), **G62=4,816** (mean perturbation); best-of-nine exceeds original K-MeansNM best-of-50 on 58/71 graphs, ties 13. This is a **larger-budget portfolio selection effect**, not evidence of superior single-initializer mean performance.
- The cross-graph unweighted average of 71 paired method mean-cut differences for `gw-screen16` is **+0.059 raw cut units**, with 16 extra cut evaluations per start. Most individual alternatives slightly underperform the paired mean control; perform equal-budget normalized graph-level comparisons in a future independent **Experiment023**.
- The research code is **not a certified full convex SDP solver**. The EVA Numba factors are nonconvex rank-restricted vector-relaxation approximations, and all scores are verified feasible signed cuts, not certified optima.
- Workflow: `.github/workflows/experiment021-complete-gset.yml`. New tests: `tests/test_eva_full_gset_completion.py`. Reproduce and verify with `python -m maxkcut.eva_full_gset_completion_cli aggregate` from a checkout containing all Experiment019–021 tracked outputs.
- PR **#51** is based on Experiment020 (#50). Do not merge without authorization. Preserve per-graph hashes and original archives; do not regenerate the 31,950 runs merely for statistics or formatting.


## Hyperplane Sweep algorithmic manuscript (2026-11-05)

- Source, related-work bibliography, build instructions and PDF workflow: [papers/hyperplane-sweep](papers/hyperplane-sweep/README.md).
- This is a **provisional research draft**. The 71 × 18 × 16 aggregate is from still-draft PR #75; the original signed-cut partitions have not been independently audited, matched-seed trajectories are not available in the compact dataset, and full raw VM archives have not been independently backed up. Do not claim certified records, superior approximation factors, or equal-compute comparisons.
- The manuscript proves conditional fixed-arc exactness and retained-GW guarantees only. The code gain-guided mode selects negative single-flip gains, although its comment describes improving flips. Boundary-guided selects small absolute gains, not geometric margins. Test this separately under a newly numbered experiment; keep Experiment025 frozen.
- Hosted Ubuntu compiles the manuscript. It does not run on or modify the university Windows VM, EVA factors, or optimization checkpoints.


## Hyperplane Sweep interactive educational companion

See [the mathematical explainer and static dashboard guide](docs/hyperplane-sweep-dashboard.md). Archive the educational PDF, LaTeX source, Python figure generator and figures in `documents/hyperplane-sweep/`; keep the interactive Pages dashboard in `dashboard/` and the manuscript in `papers/hyperplane-sweep/`. The original PDF/source archive has not yet been committed; do not claim it is published. The Pages workflow is hosted-only; no numerical computations are required.


**Pages deployment recovery (2026-11-26):** [Run 45888110773](https://github.com/heri-espino/maxkcut/actions/runs/45888110773) failed during static site preparation because the original workflow required an explainer PDF that had not been committed. The standalone HTML is present on main. The revised workflow requires only the HTML, warns if the PDF is absent, and includes its link only when the PDF is available. This is a publication-only change; the PDF, LaTeX and figures still need to be archived separately. No numerical computation or university runner is needed.

**PROPOSED EXPERIMENT025 LOCAL-ONLY MODE (2026-11-03):** For the user's storage/CPU concern, an opt-in `-PublishMode local` is being developed on a separate implementation branch. It retains all original signed-cut iteration journals and strict-best NPZ checkpoints on the Windows VM, bypasses per-chunk Git/LFS commits and pushes, and generates a compact coverage/Markdown preview after writers stop. Default mode remains `git`. **Never touch the active full-quality VM run, merge into its live `experiment025-results` branch, pull over uncommitted results, or delete the only copy.** Read [local publication runbook](notes/experiments/experiment025-local-archive-summary-publication.md). Back up the full raw archive off-VM with verifiable checksums before treating it as durable.

**NEW EXPERIMENT026 (2026-11-03):** The separate branch experiment026-hyperplane-longrun contains a 71-graph source-attributed literature target table, a resumable long-duration Hyperplane Sweep runner, hosted toy regression tests, and notes/experiments/experiment026-hyperplane-longrun.md. It reuses frozen EVA factors and optionally applies the already implemented Flip/KL/ILS refiner; original Experiment025 optimizer files and historical references are unchanged. NO production Experiment026 computation has started. Use a separate idle VM worktree, keep archives backed up off the VM, and do not call new feasible results optimality proofs.

**EVA FACTORS — EXACT LOCATION MAP (2026-11-03):** If an agent cannot find the already computed SDP/EVA inputs, read [the verified 71-graph EVA factor location and VM integrity runbook](docs/eva-factor-locations-vm.md). It maps **G1–G59 → experiment002-eva** (59), **G60–G62 → experiment021-complete-71-gset/eva-numba** (3), **G63–G67/G70/G72/G77/G81 → experiment003-eva-numba** (9), each with `cases/Gxx.json` and `factors/Gxx.npz`. The published `results/gset/experiment021-complete-71-gset/inventory.json` holds source and SHA for all 71. **Older experiment002 G60.npz is not the selected G60 factor.** The actual loader is `src/maxkcut/experiment023_methods.py::select_factor`. In the university VM interactive checkout use `C:\Users\175199\maxkcut`; a historical Actions worktree `C:\Users\175199\actions-runner\actions-runner\_work\maxkcut\maxkcut` is a different checkout. Run `python -m maxkcut.experiment023_methods inventory` from the correct repo root; do NOT recompute EVA/SDP. These are nonconvex rank-constrained EVA vectors, not certified convex SDP solutions.

## Historical Experiment027 integration notes (November 2026)

**NEW DEDICATED SEVEN-METHOD PAPER BRANCH (10 November 2026):** User requested a LaTeX research manuscript with a separate in-depth section per method. Source is under [papers/seven-rounding-methods/](papers/seven-rounding-methods/README.md), with **main.tex**, seven implemented-algorithm derivations, shared protocol/results/discussion, source TikZ figures, BibTeX, and a standard-library [data provenance check](papers/seven-rounding-methods/verify_results.py) against E025/E027 source data. Seven highest *descriptive, equal-graph, refined best-of-16* relative-to-refined-GW gains among 18 E025+3 E027: Hyperplane Sweep, Angular Gain, Angular Margin, Angular Pair, control-paired, EM–Gibbs, cut-aware K-Means. Important: E025 full raw archives remain provisionally verified; E027 audited its three new and two historical comparator methods. All seven reported results include Flip/KL/ILS, and do NOT establish raw-only hyperplane superiority. Paper branch `paper-seven-rounding-methods` is stacked on existing E027 PR #80; manuscript draft PR #82 is unmerged. Preserve numerics, methods, source, prior papers and Marp. Hosted LaTeX PDF-only workflow: [.github/workflows/seven-rounding-methods-manuscript.yml](.github/workflows/seven-rounding-methods-manuscript.yml). **No PowerPoint, no EVA/SDP/optimization rerun, never merge without authorization.**

**CURRENT MARP APPENDIX / ALGORITHM DECODER (9 November 2026):** The user requested a detailed guide to **what every algorithm name means and how it works**. The active [001–027 full Marp source](presentations/maxkcut_full_research_001_027.marp.md) is now **137 slides**: 97 historical + 20 E027 study + 20 Appendix A slides. The appendix individually explains the 9 E021 initializers, all 18 E025 methods, the 3 E027 angular methods, five early EVA variants and Flip/KL/ILS/Tabu, with implementation source refs and honest contrasts between raw rounding and postprocessing. The companion [verifier](presentations/verify_experiment027_presentation.mjs) derives expected names from `eva_kmeans_initializers.py::INIT2`, `experiment023_methods.py::METHODS` and `experiment027_angular.py::METHODS`; preserve completeness if future methods are added. [Updated presentation runbook](presentations/EXPERIMENT027_PRESENTATION.md). **Build PDF+HTML only, no PPTX**; historical 97-slide E025 deck unmodified; no numerical experiment rerun or optimizer source changed. Draft PR #80 is not merged absent authorization.

**NEXT RESEARCH PROPOSAL, NOT A RESULT — EXPERIMENT028 (9 November 2026):** User proposes **hyperplane-only** Goemans–Williamson/EVA rounding study: rotate/translate the plane and optimize **only the original signed binary cut directly**, with **NO Flip, KL, ILS, Tabu or other label-space postprocessing**. See [rigorous mathematical formulation, prior art, hypotheses, exact threshold/arc algorithms, rank caveats, and experimental gate](notes/experiments/experiment028-hyperplane-geometry-proposal.md). Existing `src/maxkcut/eva_cutaware_kmeans.py::optimal_threshold` already solves exact fixed-normal translation; `src/maxkcut/eva_direct_rounding.py::optimize_semicircle` already solves a selected angular arc; **do not claim either is new**. Novel target is interpretable geometry/landscape, balanced experimental evaluation and structure associations; affine lift `[Y|1]` enables joint rotation/translation with exact existing arc engine. Full row rank lets homogeneous planes represent every sign assignment—test numerical rank and dimension, never imply global polynomial-time solution. No Experiment028 code/VM run exists; separate branch/worktree and sequential code only after checking active agents. **Export full 001–027 Marp as PDF and HTML only, no PPTX.**

**PRESENTATION OUTPUT RESTRICTION (9 November 2026):** The user explicitly asked **not to produce PowerPoint files**. Current `.github/workflows/experiment027-marp-presentation.yml` generates *only PDF and standalone HTML*; do not add PPTX back or produce PPTX downloads unless the user changes this instruction. Prior build #42570516934 happened before the request and is historical. Keep original Marp source and SVG assets intact.

**LATEST FULL MARP PRESENTATION EDITION — Experiment001–027 (2026-11-08):** Following successful publication of all 71 Experiment027 graphs, complete new deck `presentations/maxkcut_full_research_001_027.marp.md` (117 slides: 97 historic + 20 new), **13 committed SVG results figures** in `presentations/assets/experiment027_*.svg`, reproducible Node-only SHA-checked generator `presentations/build_experiment027_figures.mjs`, manifest, source/provenance [runbook](presentations/EXPERIMENT027_PRESENTATION.md), new hosted Marp [PDF/HTML workflow](.github/workflows/experiment027-marp-presentation.yml) and verifier. **Do not edit/delete old 001–025 deck (97 slides), old numeric source or archives.** New figure data are directly from `published/experiment027/releases/experiment027-data-71g-2b313a624780291eb4dd/analysis/`, with Experiment022 graph family/sign metadata, and must not trigger EVA/SDP/refinement. The 3-method portfolio is explicitly retrospective and uses additional search budget. PR #80 remains draft, do not merge without authorization.

**EXPERIMENT027 FULL RESULTS PUBLISHED AND VERIFIED IN GITHUB INDEX (2026-11-08):** [GitHub Release 71-graph raw data](https://github.com/heri-espino/maxkcut/releases/tag/experiment027-data-71g-2b313a624780291eb4dd), `published/experiment027/latest_release.json`, 71 per-graph SHA-identified ZIP entries containing **109,159** preserved original files and approx 149 MB compressed, and [new research-results handoff](notes/experiments/experiment027-published-71-graph-results-2026-11-08.md). GitHub-hosted independent audit report confirms **71 graphs, 3,408 new seed results + 2,272 historical GW/Hyperplane Sweep comparator seed archives**; three methods each start from 16 matched GW normals. Mean equal-graph best-of-16 gain vs *refined* GW: angular-gain +0.3167%, margin +0.3027%, pair +0.2814%, but **none demonstrates superiority over historical Hyperplane Sweep** (gain 30 win / 10 tie / 31 loss; mean Δcut −0.31). Best-of-three *post-hoc* angular portfolio beats HP 42 graphs, ties 13, loses 16, but uses extra methods/search budget; do not claim equal-cost improvement. Original Experiment025 raw all-18-method histories remain VM-local and not covered by the new release. The uploader reported GitHub server SHA checking; independently download-check Release ZIPs before claiming full off-VM readback. **Never repeat EVA, old/refined experiments or edit frozen optimizer. PR #80 is draft; no merge without authorization.**

**EXPERIMENT027 DRAFT RELEASE LOOKUP FIX (2026-11-08):** VM packed all 71 graphs through G81 then hit a published-only release-by-tag lookup for a draft; patched `scripts/experiment027_publish_release.py` to find existing draft through authenticated paginated listing, fetch by ID and enumerate all 71+ assets. Use `maxkcut-exp027` worktree and `git fetch origin experiment027-angular-greedy; git merge --ff-only origin/experiment027-angular-greedy` (stop if refused), then `python scripts/experiment027_publish_release.py --graphs ALL`. Never delete draft/ZIPs, recompute EVA, force-push or alter original Experiment025 tree. Another pasted Trend Estimation directory/`experiment011` process command is unrelated. See [no-LFS runbook](docs/experiment027-release-no-lfs.md). Publication not yet confirmed.

**EXPERIMENT027 PUBLICATION BRANCH FIX (2026-11-08):** VM's valid separate results worktree is `C:\Users\175199\maxkcut-exp027` on **`exp027-local`**, not the remote PR's name; preflight covered 71 graphs/3,408 seed archives/393,169,236 bytes, but no data were uploaded. The corrected `scripts/experiment027_publish_release.py` accepts both branches ONLY if the local HEAD contains the latest fetched `origin/experiment027-angular-greedy` tip. Before rerun: `git fetch origin experiment027-angular-greedy` and `git merge --ff-only origin/experiment027-angular-greedy` on the **exp027 worktree**, then `python scripts/experiment027_publish_release.py --graphs ALL`. Stop if Git reports divergence. No switch, no rename, no reset, no force push; preserve Experiment025 old checkout. See [no-LFS release guide](docs/experiment027-release-no-lfs.md).

**CURRENT EXPERIMENT027 NO-LFS PUBLICATION (2026-11-07):** User asked to upload ALL saved experimental results to the GitHub repository without relying on possibly exhausted LFS quota. New **`scripts/experiment027_publish_release.py`** audits existing VM raw data, packages complete graph/seed iteration archives into immutable checksummed ZIPs, uploads as **GitHub Release assets (NO LFS)**, validates remote SHA256, commits a discoverable `published/experiment027/latest_release.json` plus per-file SHA manifests and regular-Git analysis, and pushes only to draft PR #80 branch. Use [no-LFS Windows VM runbook](docs/experiment027-release-no-lfs.md), **not** the superseded LFS publisher. Run from the idle exp027 VM worktree: `python scripts/experiment027_publish_release.py --graphs G1 G11 G14 --dry-run` for pilot or `--graphs ALL --dry-run` for 71 graphs, then repeat without `--dry-run` to upload. Requires GitHub CLI (`gh`) authenticated for repo releases and Git push; it does not recompute EVA/SDP, repeat old experiments or modify numerical source. Actual VM raw data are NOT yet confirmed on GitHub: user must run upload and verify `latest_release.json`/Release assets. Never force-push or merge without authorization. Historical Experiment025 18-method raw data require separate backup.

**EXPERIMENT027 REPO PUBLICATION WORKFLOW (2026-11-05):** User requires full saved Experiment027 results to be accessible from the GitHub repository without pasting them into chat. Added `scripts/experiment027_publish.py` (independent audit → immutable per-graph raw ZIP + full per-file SHA256 manifest → small CSV/JSON → Git LFS commit/push to `experiment027-angular-greedy`), LFS rule in `.gitattributes` and [VM publication instructions](docs/experiment027-publication.md). On the idle VM's **new** worktree, run `python scripts/experiment027_publish.py --graphs G1 G11 G14 --push` for the pilot or `--graphs ALL --push` only if all 71 completed. Do not solve EVA, rerun old Experiment025, alter content-hashed Experiment027 optimizer, Git-add the old worktree, or force-push. Publication has been prepared in GitHub code; **actual VM raw results are NOT pushed until the user executes it and confirms remote LFS uploads**. Historical Experiment025 raw data still require separate archival. Check remote index `published/experiment027/index.json` once it exists; never claim results without its verified presence. Do not merge PR #80 without authorization.

**CURRENT POST-RUN NEXT STEP — Experiment027 (Nov 5, 2026):** User reports numerical runs succeeded but graph coverage has not been independently checked. Run **read-only** `python scripts/experiment027_analyze.py --graphs G1 G11 G14` for pilot or `--graphs ALL` for full 71 graphs, from the Experiment027 worktree only. The new script audits historical GW/Hyperplane Sweep vs all three angular methods, 16 shared normals, original signed graph cuts, four-stage hashes, strict-best journals, accepted-normal trajectories, and creates graph-cluster paired statistics. Detailed outputs and source files are in [Experiment027 VM handoff](docs/experiment027-vm-handoff.md). Do not rerun EVA, old Experiment025 methods or modify content-hashed experiment027_angular.py; back up raw VM archives first. New analysis tool is NOT evidence of completed numerical results until run on the VM.

**CURRENT EXPERIMENT027 HANDOFF — USER-REPORTED SUCCESSFUL THREE-GRAPH PILOT (2026-11-05):** User reports successful execution of the corrected `full` G1/G11/G14 angular-greedy pilot on Windows VM. This is an execution report, **not an independently audited 9/9 cells or 144/144 seeds**; inspect local `status.json` records before making numerical claims. **START HERE:** [Experiment027 exact VM file locations, data archive map, successful pilot, SHA-pinned factors, verification and resume instructions](docs/experiment027-vm-handoff.md), then [scientific runbook](notes/experiments/experiment027-angular-greedy.md). Original checkout `$env:USERPROFILE\maxkcut` contains immutable Experiment025 raw archives, original signed graphs and separate archived EVA factor pools; new worktree `$env:USERPROFILE\maxkcut-exp027` contains new Experiment027 outputs. The correct new-only launcher is `scripts/experiment027_from_archives.py`; it verifies per-graph exact historical factor SHA256 against completed Experiment025 GW results, including G14 which lacked a case in the initially selected Experiment021 archive. **Do not use one `--factor-dir` for all graphs; do not change `scripts/experiment027_angular.py` source-hashed numerical code; never modify `src/maxkcut/*.py`, rerun EVA, rerun original 18 methods, clean either results tree, or start a second writer.** Existing exp026 checkout is a distinct project worktree; launch via selector to force exp027 imports. Hosted code validation [#42117365600](https://github.com/heri-espino/maxkcut/actions/runs/42117365600) passed 12/12 tests. Full 71-graph Experiment027 execution, off-VM backup and independent score audit are **not yet verified**. PR [#80](https://github.com/heri-espino/maxkcut/pull/80) is draft; do not merge without authorization.

**EXPERIMENT027 WINDOWS PILOT FAILURE AND NEW ARCHIVE-SELECTING LAUNCHER (2026-11-05):** A user-run G1/G11/G14 full pilot failed on G14 because the earlier `--factor-dir` assumed all graphs had Experiment021 EVA cases; the G14 case was absent. Historical Experiment025 selects factor source per graph. The new `scripts/experiment027_from_archives.py` resolves each factor by matching the complete Experiment025 GW baseline's exact factor SHA256 from the original VM repository, tests all requests before launching, and prepends Experiment027's `src` to Python imports (the traceback unexpectedly showed `maxkcut-exp026`). The frozen `scripts/experiment027_angular.py` is unchanged to preserve any completed seed fingerprints; the failed parallel call may already have saved G1/G11 work. Use `python scripts/experiment027_from_archives.py --graphs G1 G11 G14 --workers 3 --dry-run` and then the same without `--dry-run` in an idle Experiment027 worktree. Read the updated experiment runbook; no EVA or Experiment025 recomputation and no overwriting of raw outputs.

**EXPERIMENT027 ANGULAR-GUIDED EXTENSION (2026-11-05, PREPARED; NOT EXECUTED):** A new branch adds `scripts/experiment027_angular.py`, hosted-only toy tests, and [full runbook](notes/experiments/experiment027-angular-greedy.md). Three new angular margin / positive gain / pair targeted best-of-K exact semicircle search arms reuse Experiment025's immutable EVA factors, 16 GW seeds, original signed objective, and Flip/KL/ILS journal. Run no old 18 methods and no EVA. The pre-existing separate Experiment026 PR #77 is untouched. Production Experiment027 results are NOT yet available; full Experiment025 raw trajectories remain VM-local and require independent audit/off-VM backup. Keep new code OUTSIDE `src/maxkcut/` to preserve the Experiment025 frozen source fingerprint. Do not merge any numerical result without verification.\n\n**NEW MARP RESEARCH PRESENTATION (2026-11-03, stacked on draft analysis PR #75):** [Experiments001–025 94-slide deck](presentations/maxkcut_full_research_001_025.marp.md), 12 deterministic committed results SVGs, [figure generator and reproducibility runbook](presentations/EXPERIMENT025_PRESENTATION.md), hosted [GitHub Actions export workflow](.github/workflows/experiment025-marp-presentation.yml). It compares the complete 71×18 best-of-16 aggregate against refined GW-RR by graph, random/planar-family/toroidal labels, positive/signed weight type and measured original-edge degree, transitivity and negative fraction. Original 74-slide 001–023 deck preserved. No new EVA/SDP/refinement. Graphwise method winners, reference candidates and structural associations are DESCRIPTIVE; full per-seed archive/rescore and off-VM backup remain pending. Exports are PDF/PPTX/HTML Actions artifacts, not yet verified permanent binaries. Avoid touching the university VM results branch; perform slide builds on ubuntu-latest only.

The older `presentations/` directory is intentionally retained as a frozen compatibility snapshot for the Experiment027 slide verifier; newer decks remain under `documents/presentations/`. The historical Experiment028 geometric proposal is not the later numbered Experiment028 rank study. Later verified status takes precedence over historical pilot notes.

**Numerical archive policy (user instruction, 2026-11-26):** For E036 and future numerical experiments, commit only the final numerical appendix PDF as the numerical deliverable, plus compact provenance/storage manifest, scripts, protocol, and handoff. Store full trajectories, CSVs, intermediate figures, checkpoints and other large outputs outside Actions checkout on PCAG103A-13 in a durable per-experiment/run directory. Record actual absolute path, runner, run ID, file sizes and SHA-256; verify copy before publication. Actions artifacts may be temporary transport/recovery but are not durable backup. Do not upload large outputs to Git/LFS unless explicitly requested, and never delete/rewrite historical archives. No merge without authorization. E036 recovery uses compact-publication workflow; original computation and first recovery workflows retired to avoid duplicate computation or full archive push. VM copy and final PDF not yet verified.

**Experiment036 — numerical compute complete, publication recovery initiated:** [incident and recovery protocol](notes/experiments/experiment036-inertia-guided-sweep.md#publication-recovery-2026-11-26). Original compute run 45881182796 and trajectory artifact 15148452303 preserved. G48 centroid-angle roundoff only; no new numerical computation. Hosted recovery audit compares cosines, keeps cut and source checks. No merge without authorization.

**Experiment036 — prospective geometry-guided sweep:** [Protocol and reproduction](notes/experiments/experiment036-inertia-guided-sweep.md). Separate branch; reuse frozen E033/E021 data, no new SDP solve, no active VM worktree modification. Do not claim results before verification. No merge without authorization.


**Experiment036 publication update:** The later successful [LaTeX appendix publication run 45891139223](https://github.com/heri-espino/maxkcut/actions/runs/45891139223) supersedes the earlier publication-pending snapshot. [Published PDF](results/gset/experiment036-inertia-guided-sweep/full/Experiment036_Numerical_Appendix.pdf) and [self-contained LaTeX sources](results/gset/experiment036-inertia-guided-sweep/full/latex/) are in Git. The newer appendix standard above supersedes PDF-only guidance; do not rerun completed computation. VM raw archive verification is separate.


## Repository consolidation (2026-11-26)

The user authorized merging all open PRs and pruning remaining branch heads. Original PRs #70, #77, #78, #80, #82, #87–#92 were merged (stacked PRs propagated through their parent branches). PR #95 additionally integrates the successful E036 appendix and editable source. Merge commits preserve ancestry; overlapping research indexes were combined without rerunning numerical jobs. E027 legacy slide tree is retained for reproduction. Historical branch heads not integrated into main are preserved by SHA-verified archive tags, not silently merged or discarded. See [pinned cleanup inventory](notes/maintenance/branch-consolidation-20261126.json) and [cleanup workflow](.github/workflows/branch-consolidation-20261126.yml). Keep main and the VM-linked experiment025-results branch; do not delete the latter until raw VM archive backup and all writers are independently checked. New or changed heads and active-run branches fail closed. Workflow outcome must be verified from remote refs and audit artifact, not inferred from its launch. No new numerical experiment or VM operation was authorized by this maintenance task.


## Standalone rank-three hyperplane sweep tutorial

[Open in Colab](https://colab.research.google.com/github/heri-espino/maxkcut/blob/experiment038-patience300/papers/hyperplane-sweep-experiment038/hyperplane_sweep_tutorial.ipynb). All data and code are embedded; run all cells. Explicit rank 3 gives exact 3D geometry; default rank 5 compared separately. Weighted Petersen graph: exact cut 36, two optimal partitions. Seed 1 intentionally illustrates improvement from 35 to 36. Per-pass and per-coordinate EVA traces, weighted field, random hyperplane, sorted angle events, gain audits, interactive rotation, four-method patience-five demonstration and CSV/NPZ export. Hosted smoke test only; no changes to numerical benchmarks, university runner or historical results.


## Tutorial revision: rank collapse and Colab math

All notebook math uses `$...$` inline and `$$...$$` for display. The full EVA runs at dimensions 2, 3, 4 and default 5 are retained; singular-value diagnostics show near-planar convergence at every dimension. The actual 3D sweep now uses pass 3 of the rank-three run (objective about 40.147354, seed 11, cut 33→36); set DEMO_PASS=None to use the converged factor. A separate exact numerical sweep uses the converged four-dimensional factor (seed 2, cut 29→36). This preserves real 3D geometry without pretending a 4D embedding is 3D. No benchmark data are changed. Hosted notebook validation runs on push.
