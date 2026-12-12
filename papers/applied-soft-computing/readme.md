# Applied Soft Computing manuscript

Fresh draft from the uploaded Elsevier CAS v2.4 double-column template, based on main 1a259f2d5844e1dd9408a04f4a09c7720001dd1a. The original els-cas-templates/ directory is untouched. CAS class and support files are exact copies of the uploaded blobs; no custom geometry or font overrides. The numbered bibliography uses Elsevier's elsarticle-num style (TeX Live publishers). Run `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex` in this directory; upload main.tex, references.bib, cas-dc.cls, cas-common.sty, thumbnails/ and figures/ to Overleaf. See HANDOFF.md. Draft formatted for the chosen template, not yet ready for actual submission.

## Expanded section-based manuscript

Each numbered file in `sections/` is an independently editable section. Upload the entire `sections/` directory alongside main.tex to Overleaf. See [DEVELOPMENT.md](DEVELOPMENT.md) for the section-specific research plan. The manuscript restores the full theoretical development and archived statistical methodology while retaining the CAS class.

Rebuild six-method numerical tables and figures with `python build_six_method_report.py` (NumPy 2.2.6, Matplotlib 3.10.8); then run latexmk. The compact source paths are in data/parallel/trajectories/; no solver or VM access is needed.
