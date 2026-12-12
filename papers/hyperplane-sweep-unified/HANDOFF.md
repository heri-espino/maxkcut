# Handoff — unified manuscript

Original theory: PR #109 at deddd43121f44bc9c69f15af45301305254e1123; expanded draft: PR #110 at 686f7619c7ab98e96f5198d9159c688cb3d2ee5a. Both are preserved, not merged or closed. This is an independent unified candidate, with original mathematical section order, all existing theorem/proposition/lemma statements, revised crossing proof and interval-index pseudocode, added EVA rationale, computational methods, and G-set findings.

Frozen data source: main snapshot 4b6e621202ad928653c5c4d0e6b2b93d33edb408.
- results/gset/experiment038-patience300/full/refined/median/four_method_convergence.npz: full iteration grid (0–1850), 71 graphwise means and medians per method. Original CSV contains confidence-grid subset, not IQR; compute IQR across graph medians. Regenerate pointwise CI over all integer attempts using original seeded paired bootstrap, validate against archived CI values. No extrapolation.
- results/gset/experiment038-patience300/full/refined/runtime/seconds-mean/benchmark.csv and seconds-median/benchmark.csv: 500 common time points, 0–23.8098791 seconds, controlled fair-runtime-v2. Do not mix original historical runtime dashboard with the corrected clock. All five dashboards cited at pinned commit.
- Terminal results, paired comparisons and clock scope inherited from verified PR #110; original completed G-set study is four arms, not PHS.
- Figure code produces vector PDFs, PNG previews and full numerical plot data with SHA256 input hashes. Hosted Ubuntu CI only; never touch VM or rerun rounding.
- Exact CPU/RAM, factor-convergence metadata, authorship, journal choice and pending larger graph results remain to be confirmed. Check compiled PDF and renders before submission.

## Build recovery
Run 48844673396 passed the archived iteration mean, median and bootstrap CI checks, but failed constructing the first legend inside Matplotlib 3.10.3 on the unpinned Python 3.14 runner (recursive MarkerStyle/Path deepcopy). The build now selects Python 3.12 and Matplotlib 3.10.8, exercises the actual plotting function on four temporary synthetic figures before the data build, and records Python in provenance. The archive arrays, bootstrap estimator, full horizons and manuscript claims are unchanged. xurl improves line breaking for long pinned dashboard URLs. The corrected full build still requires verification; do not call the PDF current before publication.

## Applied Soft Computing draft

Separate branch based on 2713fd1ebff0a39f278556b4dffd094c32466e74. See SUBMISSION.md; eight contextual journal citations, revised abstract, early related work, separate discussion and conclusions, provisional declarations and highlights. All original numerical values and theorem statements retained. PDF rebuild required. No merge or VM runs.
