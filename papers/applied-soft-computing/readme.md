## Experiment056 update (2026-12-13)

Both Applied Soft Computing entry points now use the verified E056 evidence. The canonical single-column submission (`els-cas-templates/main.pdf`) was published in commit `9bd74c7e045ce3249c36a644f94aa36b636f84ff` (run 49081133735, 25 pages). The root double-column article retains its own original methodology, earlier sections and figures, and adds E056 calibration and interim 10M subsections, a fixed six-graph nested-budget table, and revised abstract, discussion and conclusion. Original root article is preserved at `9bd74c7e045ce3249c36a644f94aa36b636f84ff`. The two versions must not be pooled or treated as identical drafts. E056 sources and report: [`../../results/gset/experiment056-extreme-budget/interim-10m/`](../../results/gset/experiment056-extreme-budget/interim-10m/). No new numerical runs. User authorizes publication to main. The new root PDF and refreshed canonical source ZIP are built by hosted CI; verify workflow completion before treating the root PDF as current.

## Canonical submission and historical alternate

The current submission candidate is **`els-cas-templates/main.pdf`** with its self-contained `els-cas-templates/submission-source.zip` (PR #118). The double-column root `main.tex`/`main.pdf`, numbered `sections/`, generated reports and associated archived data from PR #115 retain their distinct experimental methodology and now also include the verified E056 interim evidence. Do not treat their different timing/effort comparisons as replacements for the controlled six-method manuscript. Do not modify or regenerate the canonical submission using the historical workflow. The historical build is manual only; no numerical execution or submission authorized.

# Applied Soft Computing manuscript

`els-cas-templates/main.tex` is the single-column Elsevier CAS entry point for the unified Max-Cut manuscript. Stock CAS templates are preserved unchanged. It shares the canonical scientific source and bibliography in `../../hyperplane-sweep-unified/` to avoid diverging drafts.

From the repository root, install numpy and matplotlib and run `python papers/hyperplane-sweep-unified/build_six_method_figures.py`, then run `python papers/applied-soft-computing/sync_manuscript.py` to copy the canonical inputs and six vector figures into a self-contained source tree, then `cd papers/applied-soft-computing/els-cas-templates` and run `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex`. The original STIX2 article entry point remains available. Author identities, contributions, funding and other submission declarations require author confirmation; no values were invented. Do not submit or merge automatically.

The build creates `submission-source.zip` with the editable CAS source and figures. See `els-cas-templates/SUBMISSION_CHECKLIST.md` for author confirmations. The original 26-page mathematical build succeeded before the CAS long-title compatibility error; the updated build uses the standard title layout and avoids cross-directory auxiliary lookup.


---

## Historical PR #115 README (preserved)

# Applied Soft Computing manuscript

Fresh draft from the uploaded Elsevier CAS v2.4 double-column template, based on main 1a259f2d5844e1dd9408a04f4a09c7720001dd1a. The original els-cas-templates/ directory is untouched. CAS class and support files are exact copies of the uploaded blobs; no custom geometry or font overrides. The numbered bibliography uses Elsevier's elsarticle-num style (TeX Live publishers). Run `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex` in this directory; upload main.tex, references.bib, cas-dc.cls, cas-common.sty, thumbnails/ and figures/ to Overleaf. See HANDOFF.md. Draft formatted for the chosen template, not yet ready for actual submission.

## Expanded section-based manuscript

Each numbered file in `sections/` is an independently editable section. Upload the entire `sections/` directory alongside main.tex to Overleaf. See [DEVELOPMENT.md](DEVELOPMENT.md) for the section-specific research plan. The manuscript restores the full theoretical development and archived statistical methodology while retaining the CAS class.

Rebuild six-method numerical tables and figures with `python build_six_method_report.py` (NumPy 2.2.6, Matplotlib 3.10.8); then run latexmk. The compact source paths are in data/parallel/trajectories/; no solver or VM access is needed.
