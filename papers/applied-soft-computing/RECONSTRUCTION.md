# ASC manuscript reconstruction

Base: `paper/single-column-horizontal` at `fb449a02b3a3caf00df1ae70a6f38b1df71fb45c`.
Working branch: `paper/asc-manuscript-reconstruction`. No merge, numerical experiments, factor recomputation or changes to approved figure assets.

## Changes
- Rebuilt abstract, highlights, introduction, related work, mathematical exposition, methodology, results, discussion and declarations; reduced numbered sections from thirteen to ten while retaining the source-file organization and single-column CAS style.
- Consolidated elementary lemmas into the exposition; combined the sequential policies in one pseudocode listing; retained exact sweep and parallel algorithms.
- Clarified degenerate interval labels versus full-dimensional cells, included acceptance tolerance in the probability and batch acceptance statements, proved the converse of exhaustive stationarity for an interior incumbent, and added the conditional arrangement-based strict-ascent bound.
- Distinguished batch-wide arrays in the actual G-set source from theoretical memory-bounded streaming; preserved idealized work/time estimates. Included the feasible-factor shifted GW bound and certified-gap version.
- Added reproducibly generated terminal and budget tables and reintroduced the existing resource table. Preserved the author-approved horizontal median and Holm figures with original axis limits; no new figure or altered data. All other reports remain available as supplements.
- Used a more descriptive title; original preserved in Git history.

## Reproduction and checks
From this directory:
```sh
python build_reconstruction_tables.py
python check_references.py
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
```
The table generator checks all twelve means against E059 graphwise data, all 30 Holm-adjusted probabilities, and the cohort sizes. G-set table contrasts and resource values were checked against the frozen CSVs. The new text retains the known numerical results, timing diagnostic, statistical conclusions, and selected-reference definitions. No new raw experiment was performed.

The local environment has incomplete TeX Live setup (missing pdflatex format and packages); the hosted reconstruction workflow is intended to compile using the original CAS template and unchanged assets. Until a successful compile is published, the inherited main.pdf is the previous manuscript, not the reconstruction. Verify the new PDF and its visual layout before submission.

## Remaining author review
- Author list, affiliations, correspondence, CRediT, funding, competing interests, permanent data archiving and final AI disclosure.
- Verify current journal author instructions (official scope confirmed; detailed guide inaccessible in the previous search).
- Independent proof and citation review, raw numerical audit and final typeset inspection.
- Matched-resource, repeated-factor and repeated-start large-network validation and end-to-end refinement are open scientific questions, not completed experiments.
- Verify journal-specific title, abstract, highlights and reference formatting.
