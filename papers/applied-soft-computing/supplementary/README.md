**Reference URL availability:** the upstream Quicopt and OpenIsing historical commit URLs recorded in the older documentation returned 404 on verification. The bibliography links to verified accessible upstream revisions 74e97fd46b0864a0d7f5bfa107ee9f13bf850dad and 8be362e01208ad8d484dd009e80c07550385e664 (each contains 71 G-set entries). They identify the source collections, not exact historical row versions. The original 5 November snapshot and nine toroidal overrides are the authoritative numerical provenance; no denominator changed. The reference audit passed in run 49209571055.

# Section 11 supplementary evidence

The original Section 11 source at commit `85f44de9f064ae4247b7ea6a0601170d1cd84e5a` is preserved in [section11-extended-results.tex](section11-extended-results.tex). It is an archival source excerpt, not part of the active build. Additional plots: [paired gain matrix](../figures/six-pairwise-gains.pdf), [per-graph quality](../figures/hs96-mean-quality.pdf), [quality–cost summary](../figures/six-quality-cost.pdf). All original numerical tables and CSV/NPZ files remain in [generated](../generated). [Historical frozen-factor extension](https://github.com/heri-espino/maxkcut/tree/e5c004c35d445a4b495eeb4f86cf4705e6e378a7/results/gset/experiment038-patience300/full/refined/parallel-hs32) and [extended-budget numerical report](https://github.com/heri-espino/maxkcut/blob/9bd74c7e045ce3249c36a644f94aa36b636f84ff/results/gset/experiment056-extreme-budget/interim-10m/Experiment056_Interim_10M_Report.pdf), [separate calibration](https://github.com/heri-espino/maxkcut/blob/9bd74c7e045ce3249c36a644f94aa36b636f84ff/results/gset/experiment056-extreme-budget/dashboard/Experiment056_Current_Results_Dashboard.pdf). No new experiments or numerical changes.

## Complete six-method reports

- [G-set six-method convergence: mean by completed iteration](https://github.com/heri-espino/maxkcut/blob/5c6f439b6faa67ebf3e43565657e854edf26ef37/results/gset/experiment038-patience300/full/refined/six-methods/iterations-mean/Experiment038_iterations_mean_Six_Method_Dashboard.pdf)
- [G-set six-method convergence: median by completed iteration](https://github.com/heri-espino/maxkcut/blob/5c6f439b6faa67ebf3e43565657e854edf26ef37/results/gset/experiment038-patience300/full/refined/six-methods/iterations-median/Experiment038_iterations_median_Six_Method_Dashboard.pdf)
- [G-set six-method convergence: mean by elapsed search time](https://github.com/heri-espino/maxkcut/blob/5c6f439b6faa67ebf3e43565657e854edf26ef37/results/gset/experiment038-patience300/full/refined/six-methods/seconds-mean/Experiment038_seconds_mean_Six_Method_Dashboard.pdf)
- [G-set six-method convergence: median by elapsed search time](https://github.com/heri-espino/maxkcut/blob/5c6f439b6faa67ebf3e43565657e854edf26ef37/results/gset/experiment038-patience300/full/refined/six-methods/seconds-median/Experiment038_seconds_median_Six_Method_Dashboard.pdf)
- [G-set six-method comparisons: per-instance quality, paired contrasts and computational resources](https://github.com/heri-espino/maxkcut/blob/5c6f439b6faa67ebf3e43565657e854edf26ef37/results/gset/experiment038-patience300/full/refined/six-methods/comparisons/Experiment038_Six_Method_Comparisons.pdf)

All reports include the six policies on the 71 graphs; iteration counts for PHS are completed batches.

## Historical methodology

The former four/five-method replay narrative and planned large-network protocol are preserved in [the previous methodology](section10-previous-methodology.tex) and the [prior complete manuscript](https://github.com/heri-espino/maxkcut/blob/0a9ed8a1b22e3bae92349685ec9e9dbb791aa125/papers/applied-soft-computing/main.pdf). These are not part of the active six-method benchmark. The old bibliography is retained at the same commit.

## Terminal paired comparison visualizations

[Heatmap](../figures/six-paired-terminal-heatmap.pdf) shows column minus row in pp, matching Table 2. [Pairplot](../figures/six-terminal-pairplot.pdf) uses the actual 71 graphwise terminal means, with all 30 ordered comparisons and six histograms on the diagonal. [Graphwise CSV](../generated/six-terminal-graphwise.csv), [matrix CSV](../generated/six-terminal-heatmap.csv), [provenance](../generated/terminal-pairwise-provenance.json). Reproduce with `python papers/applied-soft-computing/plot_terminal_pairwise.py` (NumPy 2.2.6, Matplotlib 3.10.8).

The active manuscript presents two separate complete 6-by-6 figures. The heatmap is a signed, antisymmetric matrix with zeros on the diagonal. The pairplot uses the winning method's histogram color above or below equality; ties are gray. The lossless 600-dpi PNG is embedded in LaTeX; a raster-only PDF is also available. All 15 unique contrasts are still validated against Table 2.

## Incomplete large-network evaluation

[SNAP/DIMACS10 consolidated partial numerical report](https://github.com/heri-espino/maxkcut/blob/532550ed034d308ebda30ca0413fd8290500ac64/results/snap/SNAP_Partial_Report.pdf). Frozen incomplete snapshot, not a completed benchmark; no results pooled with G-set.

**Latest visual style:** use authors' AwesomeFigures palette (hues 79/204/319/144/19/264, contrast ratio 1.4, start luminance .66, chroma .35, alpha .8, white background and preserve_apparent), pinned to package commit d673decd59132094d0763c9e22d4fd6098ff6def. Method order GW, KMeansNM, HS, CHS, PHS32, PHS96. Curves solid, no markers; retain exact step geometry and original 25/50/75/95 fan and IQR. Pairplot winner colors match histograms; equality line solid, ties gray, full 600-dpi raster retained. Keep heatmap diverging and manuscript STIX typography. Restyle active figures using `restyle_manuscript_figures.py` from archived arrays; preserve original fan alternatives and historical numerical reports. Paper-specific 10M figure derived from frozen matched curves and paired contrasts. Validate input hashes, all figures in Section 11 and SNAP link. No new optimization. Prior manuscript at 14cdbba4b15c64750106831e8c71e61d4e7a3e51.


## Exact reference denominators

[All 71 reference cuts](gset-reference-values.csv), derived from [frozen November 5 snapshot](https://github.com/heri-espino/maxkcut/blob/082aa6f7c0db6e09329ff7c4197918b9d9532ef3/documents/presentations/data/experiment025_gset_reference_snapshot_2026-11-05.csv) and the nine conditional canonical-graph optimum references from [Glass and Feder, Table 1](https://arxiv.org/abs/2606.28478). This table records the denominators actually used, not newer best-known records. Validate with `python papers/applied-soft-computing/verify_reference_normalization.py`.
