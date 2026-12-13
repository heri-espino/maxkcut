# Unified hyperplane-sweep manuscript

Retains the original theory manuscript (PR #109, deddd43121f44bc9c69f15af45301305254e1123) and integrates the computational study (PR #110, 686f7619c7ab98e96f5198d9159c688cb3d2ee5a) without changing either draft. STIX2, A4, 11 pt, original margins and theorem structure.

Use Python 3.12 (as pinned in the hosted build). From the repository root:
```bash
python -m pip install numpy==2.2.6 matplotlib==3.10.8
python papers/hyperplane-sweep-unified/build_six_method_figures.py
cd papers/hyperplane-sweep-unified
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
```
The six-method figure script reads the published benchmark CSVs, verifies terminal summaries, common initial values and the reporting horizons. The previous four-method figures and build_figures.py remain archived, but are not used by the current manuscript. It does not run EVA or rounding. Four vector PDFs, numerical CSV data, source hashes and software versions are generated. PNG previews and rendered pages are CI artifacts. Source dashboards are cited in the manuscript. See HANDOFF.md for provenance and limitations.

The small-instance tables in `small-exact.tex` use frozen E054/E055 data under `data/small-exact/`; run `python papers/hyperplane-sweep-unified/verify_small_exact.py` from the repository root. See HANDOFF.md for pinned source paths and interpretation.


E056 preliminary figure: run `python scripts/experiment056_current_dashboard.py` from the root; see `results/gset/experiment056-extreme-budget/dashboard/README.md`.
