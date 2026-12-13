# Event-Driven Hyperplane Sweeps for Max-Cut

This directory contains a standalone mathematical and algorithmic manuscript. It is intentionally separate from empirical reports and does not cite repository-specific runs, benchmark outputs, or experiment identifiers.

## Scope

The manuscript studies objective-aware rounding of a fixed SDP-derived vector factor. Its principal topics are:

- the hyperplane arrangement induced by the embedded vectors;
- exact event enumeration along a selected great semicircle;
- signed cut-gain updates and the \(O(nd+m+n\log n)\) line-search bound;
- repeated random tangent searches and their monotonicity properties;
- synchronous batches of independent tangent searches;
- the induced fitness-landscape interpretation;
- the conditions under which a Goemans--Williamson guarantee is inherited.

The manuscript explicitly acknowledges Burer, Monteiro, and Zhang (2002), whose Procedure-CUT already performs deterministic angular enumeration in a rank-two representation. It does not claim novelty for sorting angular crossing events.

## Files

- **main.tex**: document class, STIX2 typography, page geometry, theorem environments, abstract, and bibliography inclusion.
- **theory.tex**: complete mathematical development, algorithms, propositions, proofs, related work, and limitations.
- **references.bib**: bibliographic records for cited literature.
- **AGENTS.md**: manuscript-specific instructions for future contributors.
- **HANDOFF.md**: current status and review checklist.

## Typesetting

The manuscript uses STIX2 text and mathematics, 11-point A4 paper, and 30 mm left/right margins with 29 mm top/bottom margins. This gives it more generous margins than the earlier short technical note.

## Build

Install a TeX Live distribution with STIX2, latexmk, natbib, algorithm, and algpseudocode, then run:

~~~bash
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
~~~

The GitHub Actions workflow at .github/workflows/hyperplane-sweep-theory.yml compiles the manuscript, checks references and embedded STIX fonts, and publishes the resulting PDF to this branch.

## Submission metadata

The author block is anonymized because the author list and order were not specified for this separate manuscript. Replace it only after authorship and affiliations have been confirmed. No journal-specific formatting has been imposed because no target journal was specified.
