# Applied Soft Computing manuscript

`main.tex` is the single-column Elsevier CAS entry point for the unified Max-Cut manuscript. Stock CAS templates are preserved unchanged. It shares the canonical scientific source and bibliography in `../../hyperplane-sweep-unified/` to avoid diverging drafts.

From the repository root, install numpy and matplotlib and run `python papers/hyperplane-sweep-unified/build_six_method_figures.py`, then `cd papers/applied-soft-computing/els-cas-templates` and run `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex`. The original STIX2 article entry point remains available. Author identities, contributions, funding and other submission declarations require author confirmation; no values were invented. Do not submit or merge automatically.
