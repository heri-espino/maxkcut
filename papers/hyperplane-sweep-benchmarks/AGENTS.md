# Manuscript-specific agent instructions

1. Read this file, README.md, and the repository-level AGENTS.md before editing.
2. Keep this manuscript standalone. Do not add repository experiment identifiers or run links to manuscript prose. Include only source-verified completed benchmark data; mark unfinished cohorts as pending.
3. Do not claim novelty for angular event enumeration. Burer, Monteiro, and Zhang (2002), Section 4, Procedure-CUT, is a direct predecessor and must remain explicitly acknowledged.
4. Preserve the distinction between exact maximization over the open event intervals of one selected great semicircle, optimization over the full family of hyperplane-realizable cuts, and the unrestricted Max-Cut optimum.
5. State the event-boundary convention precisely. Simultaneous roots are processed as one group. Boundary-only partitions at coincident events are not included in the open-interval theorem; do not silently claim closed-arc exactness.
6. The signed Goemans--Williamson statement requires an optimal SDP factor for the approximation guarantee against OPT, a uniform initial normal, and pathwise retention of the initial cut. For a merely feasible factor, state the bound only in terms of that factor's SDP objective or a certified SDP gap.
7. A parallel batch must evaluate all tangent directions from one frozen incumbent and accept at most one best candidate after the batch. Do not describe it as sequentially updating between directions.
8. Compile with STIX2, A4, 11 pt, and the specified generous margins. Check undefined citations/references, overfull boxes, embedded fonts, and every rendered page.
9. Preserve the existing collaborative manuscript branch and pull request. This directory is an independent manuscript. Do not merge any branch or pull request without explicit authorization.
10. Do not run numerical optimization as part of manuscript preparation.
