# Applied Soft Computing — submission-oriented draft

Target: https://www.sciencedirect.com/journal/applied-soft-computing/publish/guide-for-authors

Base: 2713fd1ebff0a39f278556b4dffd094c32466e74 (unified manuscript). Source branch and PRs #109 and #110 remain untouched. This branch changes presentation and literature positioning only; no numerical runs or proof claims changed. The inherited PDF is stale until the hosted compilation publishes a new one.

## Editorial model
The accessible publisher previews of Wu et al. (2015, doi:10.1016/j.asoc.2015.04.033) and Mehrizi et al. (2024, doi:10.1016/j.asoc.2024.112109) motivate the progression introduction / problem and methods / computational evaluation / conclusions. The latter also shows CRediT and conflict declarations. Ngoo et al. (2024, doi:10.1016/j.asoc.2024.111947) provides a methodological taxonomy for hybrid mathematical programming and heuristics, not a template for an original research article. The related work now precedes the formulation. The theory remains in the body in this first draft. The title emphasizes objective-aware rounding; abstract reports only completed sequential evidence. Numbered references in citation order; retain the existing STIX2 draft style until the current journal template is confirmed.

## Citation audit
Eight new Applied Soft Computing entries are cited in context, not merely appended. Publisher preview and indexed metadata were used; full text was not universally accessible. Eftimov and Korošec is 2019 (not 2020). Shi and Zhang has a corrigendum (doi:10.1016/j.asoc.2018.06.029); check it before citing detailed claims. The balanced partitioning references do not solve Max-Cut. No direct performance superiority over TSHEA or other full solvers is asserted. No claim to implement pDSC. Check exact author spelling against DOI export at final review.

## Submission blockers
- Retrieve the current author guide directly; ScienceDirect guide retrieval was blocked in this review. Confirm article class, length, highlights, graphical abstract and review anonymity requirements. The current STIX2 draft is not asserted to be Elsevier-compliant.
- Complete PHS32/PHS96 and SNAP/DIMACS10; check protocols against final archived results. Do not substitute preliminary outputs for the completed paired study.
- Add independent random-plane, parallel GW, factor sensitivity and matched refinement comparisons if feasible; distinguish required evidence from optional extension.
- Confirm reference cuts, CPU/RAM, factor convergence, solver construction times and data archive. No new optimization during drafting.
- Confirm author contributions, funding, competing interests, acknowledgments, data/code availability, AI-assisted research-code disclosure, and final manuscript declaration with all authors.
- Verify citations, compile, inspect every rendered page and update PDF from current sources. Highlights are a separate provisional text file. No graphical abstract created; confirm requirement and policy first.

## AI-assisted drafting
ChatGPT assisted with literature discovery, organization and prose. Authors must verify all references, proofs, implementation, claims and disclosures. See https://www.elsevier.com/about/policies-and-standards/generative-ai-policies-for-journals.
