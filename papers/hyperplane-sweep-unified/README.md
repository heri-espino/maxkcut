# Unified hyperplane-sweep manuscript

Retains the original theory manuscript (PR #109, deddd43121f44bc9c69f15af45301305254e1123) and integrates the computational study (PR #110, 686f7619c7ab98e96f5198d9159c688cb3d2ee5a) without changing either draft. STIX2, A4, 11 pt, original margins and theorem structure.

Use Python 3.12 (as pinned in the hosted build). From the repository root:
```bash
python -m pip install numpy==2.2.6 matplotlib==3.10.8
python papers/hyperplane-sweep-unified/build_figures.py --smoke-test
python papers/hyperplane-sweep-unified/build_figures.py
cd papers/hyperplane-sweep-unified
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
```
The figure script reads existing archived NPZ/CSV data and verifies the original bootstrap confidence indices, terminal and initial aggregate quality, and common reporting horizons. It does not run EVA or rounding. Four vector PDFs, numerical CSV data, source hashes and software versions are generated. PNG previews and rendered pages are CI artifacts. Source dashboards are cited in the manuscript. See HANDOFF.md for provenance and limitations.
## Applied Soft Computing draft

See [SUBMISSION.md](SUBMISSION.md) for editorial decisions, reference audit, unresolved submission requirements and pending experiments. This branch is not submission-ready. The source PDF is current only after the hosted build completes.
