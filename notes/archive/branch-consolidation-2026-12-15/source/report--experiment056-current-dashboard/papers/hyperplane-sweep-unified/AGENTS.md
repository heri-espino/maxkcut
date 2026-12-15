# Manuscript-specific agent instructions

1. Read this file, README.md, and the repository-level AGENTS.md before editing.
2. Keep this manuscript standalone. Preserve the original theoretical exposition and verified empirical benchmark. Cite the original numerical dashboards as supplementary material. Do not present pending SNAP/DIMACS10 outcomes as complete. The six-method G-set comparison, including PHS-32/96, is complete.
3. Do not claim novelty for angular event enumeration. Burer, Monteiro, and Zhang (2002), Section 4, Procedure-CUT, is a direct predecessor and must remain explicitly acknowledged.
4. Preserve the distinction between exact maximization over the open event intervals of one selected great semicircle, optimization over the full family of hyperplane-realizable cuts, and the unrestricted Max-Cut optimum.
5. State the event-boundary convention precisely. Simultaneous roots are processed as one group. Boundary-only partitions at coincident events are not included in the open-interval theorem; do not silently claim closed-arc exactness.
6. The signed Goemans--Williamson statement requires an optimal SDP factor for the approximation guarantee against OPT, a uniform initial normal, and pathwise retention of the initial cut. For a merely feasible factor, state the bound only in terms of that factor's SDP objective or a certified SDP gap.
7. A parallel batch must evaluate all tangent directions from one frozen incumbent and accept at most one best candidate after the batch. Do not describe it as sequentially updating between directions.
8. Compile with STIX2, A4, 11 pt, and the specified generous margins. Check undefined citations/references, overfull boxes, embedded fonts, and every rendered page.
9. Preserve the existing collaborative manuscript branch and pull request. This directory is an independent manuscript. Do not merge any branch or pull request without explicit authorization.
10. Do not run numerical optimization as part of manuscript preparation.

11. Reproduce current six-method figures from the frozen published summaries via build_six_method_figures.py; build_figures.py is the historical four-method generator. Keep all source data and the two original drafts unchanged. Full horizon is the maximum observed attempt/time, not the nominal cap. Preserve graph-level paired bootstrap, IQR semantics, and carry-forward conventions.

12. Small-instance E054/E055 validation is completed and separate from the completed G-set comparison and pending SNAP/DIMACS10 study. Preserve the verified-optimum versus numerical classification distinction, conditional post-initial discovery times and different timing scopes. Run verify_small_exact.py before compiling. Do not rerun experiments.


E056 pilot: no extrapolation to missing budget support; distinguish fixed historical targets from equal-direction comparisons and pending 10M.
