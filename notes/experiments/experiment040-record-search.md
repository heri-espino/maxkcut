# Experiment040 — eight-hour record-seeking elite continuation

Prospective. Based on the successful Experiment039 publication commit eda23f141b6ef979a3dc66d0319e75a0d33ac1c6, run 46434283695, verified source archive on PCAG103A-13. Freeze E039 graphwise portfolio best (99.54495490297839% graph-equal mean, 20 references matched, zero exceeded). No new EVA, no new SDP, no mutation of E039 or historical data.

## Scientific protocol

Read and SHA-verify 720 final partitions per graph (three SDP initializers × 30 starts × eight arms) using the E039 published manifest and local archived metadata. Independently rescore all 51,120 source labels on the original signed edge list, verify against E039 per-start CSV and per-graph published best. Exclude pilot random initialization to retain the previously reported comparison. Canonicalize global complements; choose at most 16 elite partitions per graph, preserving the four highest distinct cuts then Hamming-diverse candidates (at least 1% distance where available), filling remaining slots by quality.

Allocate an **eight-hour shared active wall-clock search budget** on PCAG103A-13, up to 16 independent graph workers, one BLAS/Numba thread. This is not eight hours per graph. Input verification and final audit/reporting are outside the search budget. No simultaneous search on the same graph. Schedule smallest cumulative search seconds / fixed weight: uncertified matched references weight 3; uncertified within 0.1 percentage points weight 2; other uncertified weight 1; certified but not yet attained weight 0.5; certified optimum attained weight 0. Thus initially 69 eligible graphs. Stop searching a certified graph between slices if its optimum is attained; never stop merely because an uncertified reference is matched or exceeded. Stop globally at the deadline (minor operation/checkpoint overrun possible), or if all optima are certified and attained.

Each up-to-30-second slice starts from best elite (odd slice) or sampled elite (even slice). Cycle adaptive perturbation, tabu, adaptive perturbation, path relinking using actual E039 implementations (BLS-inspired, not faithful BLS; no novel method claim). Return best historical cut and refresh elite; share guides across all initializers. All strict within-slice improvements retained and independently rescored. Save one atomic NPZ per completed slice with predecessor SHA-256, labels, elite pool, costs, timings, operations and RNG seed namespace. Resume same run ID using last complete checkpoints and saved elapsed search time; an unfinished slice and small amount of uncheckpointed time may be lost, not a bitwise exact optimizer-state continuation. Budget is active wall time across attempts, excluding preparation/audit. Prior archive read-only. Source identities and parameters checked on resume.

## Reporting

Report all 71 graphs: E039 baseline versus E040 best, exact original signed cuts, normalized quality, per-graph gain, gaps, certified optima reached, time allocation, global best-record step curves, candidate reference exceedances. Record means are oracle portfolio maxima, not a single fixed algorithm or equal-budget comparison. Archived BKS is not necessarily current literature BKS or optimum. Do not claim a new public record without independently checking the current benchmark and original labels. Certified references cannot be exceeded. Archive source paths, file sizes and SHA-256 for every checkpoint; keep raw checkpoints on VM, Git only small summary, graph/event data, manifest and STIX2 appendix with editable LaTeX and figures.

## Reproduction

From repository root, existing maxkcut Conda:
`python scripts/experiment040_record_search.py --test`
`python scripts/experiment040_record_search.py --source <E039 archive> --archive <E040 archive> --hours 8 --workers 16`
Archive path %USERPROFILE%/maxkcut-archives/experiment040/run-RUN_ID. Rerun same failed compute job to resume, no new run ID for recovery. Reporting uses only compact data. GitHub job timeout 540 minutes allows overhead beyond eight hours; no step timeout override. Hosted validation gate plus VM import and synthetic checks. Never merge without authorization.
