# Fan-chart alternatives for Figures 1–2

Six vector PDFs and PNGs for visual selection, with the same 71 graphs, 30 paired starts and six methods as the current double-column manuscript. No optimization rerun or paper change. All x ranges are 0–100K (linear) and 1–100K (log); y limits identical across options within each statistic. Existing 95% mean intervals and 50% median IQR are reconciled against the frozen NPZ before plotting.

| Option | Levels | Mean | Median |
|---|---|---|---|
| A | 50, 95% | [PDF](A-50-95-mean.pdf) / [PNG](A-50-95-mean.png) | [PDF](A-50-95-median.pdf) / [PNG](A-50-95-median.png) |
| B | 50, 80, 95% | [PDF](B-50-80-95-mean.pdf) / [PNG](B-50-80-95-mean.png) | [PDF](B-50-80-95-median.pdf) / [PNG](B-50-80-95-median.png) |
| C | 25, 50, 75, 95% | [PDF](C-25-50-75-95-mean.pdf) / [PNG](C-25-50-75-95-mean.png) | [PDF](C-25-50-75-95-median.pdf) / [PNG](C-25-50-75-95-median.png) |

[All six in one PDF](Fan_Chart_Options.pdf).

Central level c corresponds to quantiles (1-c)/2 and (1+c)/2, c in [0,1]. Mean bands use the original 10,000 paired graph-bootstrap replicates (LCG seed 3801); they are pointwise, not simultaneous. Median bands quantify empirical dispersion across graphwise medians; they are not confidence intervals for a median estimator. Outer rings are lighter, inner regions darker; actual hue corresponds to each method. No artificial uncertainty or band interpolation. Numerical bands are saved to CSV/NPZ with provenance.

Reproduce from repository root: `python papers/applied-soft-computing/plot_evaluation_fan_options.py` (NumPy 2.2.6, Matplotlib 3.10.8). Hosted workflow uses archived per-graph statistics; the university VM and GPU are unnecessary. User selected Option C for the mean dashboard and the original IQR-only dashboard for the median on 2026-12-13. The approved mean PDF/PNG is installed byte-for-byte at the active six-evaluations-mean paths. All alternatives remain archived.
