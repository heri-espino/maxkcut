# Handoff

## Current state

A standalone theoretical manuscript has been created from the mathematical and algorithmic content of the hyperplane-sweep work. It is deliberately separated from empirical reports and makes no repository-run claims.

## Mathematical scope

- Fixed factor \(Y\) with unit rows.
- Great-semicircle normal path \(r(\theta)=r\cos\theta+u\sin\theta\).
- One crossing event per nondegenerate row with \(b_i=\langle y_i,u\rangle\ne0\).
- Exact maximization over open event intervals, plus explicit retention of the incumbent.
- Signed flip-gain updates.
- Repeated random tangent search and synchronous parallel batches.
- Finite strict-improvement count and a conditional probability-of-improvement formula.
- Optimality within the hyperplane-realizable family when all tangent directions are searched.
- Additive-shift Goemans--Williamson guarantee for signed weights under the stated assumptions.

## Required review

1. Confirm author list, order, affiliations, and corresponding-author details.
2. Decide the target journal and apply its formatting and length requirements.
3. Independently check the signed-weight shifted guarantee and all quantifiers in the directional-optimality proposition.
4. Decide whether a separate closed-arc variant should evaluate boundary-only cuts at coincident events. The present theorem is intentionally restricted to open intervals, matching the event-scan definition.
5. Inspect the compiled PDF and confirm the STIX2 font embedding.

## Build

~~~bash
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
~~~

No numerical experiment or optimization run is required to build this manuscript.
