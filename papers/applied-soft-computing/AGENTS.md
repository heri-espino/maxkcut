**Fan-chart selection:** three alternative central-band sets (50/95, 50/80/95, 25/50/75/95) for mean and median evaluation dashboards; see `papers/applied-soft-computing/figures/fan-chart-options/README.md`. Use frozen graph-level data and original paired bootstrap; median empirical dispersion, not confidence. Keep active paper unchanged until user chooses. No numerical reruns.


## Evaluation dashboards — 100K shared horizon

Figures 1–2 use a left linear axis [0, 100000] and right true log axis [1, 100000], with the same archived mean/CI or median/IQR values, method styles and shared vertical limits. Zero is not defined on a logarithmic axis. Stopped incumbents retain their archived values; no new computation, interpolation or artificial extension. Regenerate using `python papers/applied-soft-computing/plot_evaluation_dashboards.py` from the repository root (or run the full `build_six_method_report.py` in the manuscript directory). The fast plot-only script checks NPZ against the CSV at every coordinate and writes a provenance receipt; the full report generator uses the same plot function. The active two-column PDF is compiled on the hosted GitHub Actions runner and committed to main; the historical single-column draft is unchanged.

## Active manuscript: double-column CAS only

The sole active Applied Soft Computing manuscript is [main.pdf](main.pdf), built from `main.tex` (Elsevier `cas-dc`) and `sections/`. User requested the two-column format and a denser extended-budget subsection. E056 calibration details and original figure remain in the frozen supplementary dashboard; the paper uses nested 10K–10M budgets on the six matched graphs and the seven-graph historical target attainment. All numerical archives are unchanged. The previous single-column draft and ZIP under `els-cas-templates/` are **historical snapshots only**, preserved for reproducibility, not active submission files; do not rebuild them. Earlier double-column version is preserved at commit `b3f1500653f892fa7048559c52ce618faa75cefe`. Build with `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex` in this directory, or the hosted `compile-applied-soft-computing-e056.yml` workflow. User authorized main publication; no new numerical work. Author declarations and final visual review remain required.

## Historical notes (superseded format decisions)

## Experiment056 update (2026-12-13)

Both Applied Soft Computing entry points now use the verified E056 evidence. The canonical single-column submission (`els-cas-templates/main.pdf`) was published in commit `9bd74c7e045ce3249c36a644f94aa36b636f84ff` (run 49081133735, 25 pages). The root double-column article retains its own original methodology, earlier sections and figures, and adds E056 calibration and interim 10M subsections, a fixed six-graph nested-budget table, and revised abstract, discussion and conclusion. Original root article is preserved at `9bd74c7e045ce3249c36a644f94aa36b636f84ff`. The two versions must not be pooled or treated as identical drafts. E056 sources and report: [`../../results/gset/experiment056-extreme-budget/interim-10m/`](../../results/gset/experiment056-extreme-budget/interim-10m/). No new numerical runs. User authorizes publication to main. The new root PDF and refreshed canonical source ZIP are built by hosted CI; verify workflow completion before treating the root PDF as current.

## Canonical submission and historical alternate

The current submission candidate is **`els-cas-templates/main.pdf`** with its self-contained `els-cas-templates/submission-source.zip` (PR #118). The double-column root `main.tex`/`main.pdf`, numbered `sections/`, generated reports and associated archived data from PR #115 retain their distinct experimental methodology and now also include the verified E056 interim evidence. Do not treat their different timing/effort comparisons as replacements for the controlled six-method manuscript. Do not modify or regenerate the canonical submission using the historical workflow. The historical build is manual only; no numerical execution or submission authorized.

Read root AGENTS.md, readme.md and HANDOFF.md before editing. Use the original CAS class, preserve the template and source evidence, report only audited outcomes. No numerical runs or self-hosted runner use for drafting. No merge or submission without authorization.

Edit the relevant numbered section under sections/ rather than flattening main.tex. Read DEVELOPMENT.md and the frozen unified source referenced in HANDOFF.md before modifying mathematics or methodology. Preserve formal statements, cross-references, signed-weight caveats and audited experimental evidence. Distinguish proposed controls from completed experiments.
