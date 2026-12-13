# Experiment046 — ten remaining recommended-rank graphs, mixed-precision EVA and rounding

**Status (2026-12-04):** scope corrected after inspecting Experiment043's published coverage. Experiment043 completed all four rounding methods and 48 paired starts for Amazon, DBLP, Delaunay n21, RGG n2 21 and YouTube (960 trajectories). Experiment046 excludes those five and covers the other ten graphs only. Hosted validation and source compilation passed on [run 47389512631](https://github.com/heri-espino/maxkcut/actions/runs/47389512631); its factor job is queued behind the still-running E045 memory-calibration job [47367494567](https://github.com/heri-espino/maxkcut/actions/runs/47367494567). The obsolete five-graph E046 runs 47383989005 and 47384800829 were cancelled. No old factor or rounding result is recomputed. The live 94.3 GB RAM / 480.5 GB disk preflight must pass before any new EVA factor starts. No Experiment046 numerical result is claimed yet.

## 1. Scope and provenance

The source benchmark contains 15 SNAP/DIMACS10 instances. Experiment043's committed coverage file is:

results/snap/experiment043-recommended-rank/partial-47277214527/coverage.json

It identifies these five complete graphs, which are explicitly excluded:

- Amazon
- DBLP
- Delaunay n21
- RGG n2 21
- YouTube

Experiment046 includes exactly the ten missing graphs below. It uses the same graph specifications, edge counts, literature-reference provenance and recommended-rank rule as Experiment043:

\[
p_i=\left\lceil\sqrt{2(n_i+1)}\right\rceil.
\]

No rank reduction is allowed.

## 2. Ten graphs and frozen factor representation

All ten remaining graphs use row-scaled int16 coordinates with a positive float32 scale per vertex. At their recommended dimensions, the float64 factors exceed the 80 GB process-RSS ceiling. The int16 representation is therefore used for every graph in this remaining subset; no graph is silently skipped or assigned a lower rank.

| Graph | Vertices \(n\) | Edges \(m\) | Recommended rank \(p\) | Factor size | Estimated working RAM |
|---|---:|---:|---:|---:|---:|
| adaptive | 6,815,744 | 13,624,320 | 3,693 | 50.37 GB | 64.00 GB |
| AS365 | 3,799,275 | 11,368,076 | 2,757 | 20.96 GB | 29.05 GB |
| great-britain | 7,733,822 | 8,156,517 | 3,933 | 60.87 GB | 75.43 GB |
| hugetrace-00000 | 4,588,484 | 6,879,133 | 3,030 | 27.82 GB | 36.42 GB |
| hugetric-00000 | 5,824,554 | 8,733,523 | 3,414 | 39.79 GB | 50.80 GB |
| hugetric-00010 | 6,592,765 | 9,885,854 | 3,632 | 47.92 GB | 60.52 GB |
| liveJournal | 3,997,962 | 34,681,189 | 2,828 | 22.63 GB | 34.74 GB |
| M6 | 3,501,776 | 10,501,936 | 2,647 | 18.55 GB | 26.06 GB |
| NLR | 4,163,763 | 12,487,976 | 2,886 | 24.05 GB | 32.87 GB |
| rgg_n_2_22 | 4,194,304 | 30,359,198 | 2,897 | 24.32 GB | 36.05 GB |

The factor-size calculation is

\[
B_i=2n_ip_i+4n_i
\]

bytes: int16 coordinates plus one float32 scale per vertex. The ten final factors require approximately 337.28 GB in aggregate.

For each unit row \(y_i\in\mathbb R^{p_i}\), the stored representation is

\[
a_i=\max_j|y_{ij}|,\qquad
q_{ij}=\operatorname{round}\left(32767\frac{y_{ij}}{a_i}\right),
\qquad
s_i=\frac{1}{\|q_i\|_2},
\qquad
\widehat y_i=s_iq_i.
\]

The positive row scale preserves hyperplane signs and sweep event-angle ratios. EVA local fields, norms, dot products, objective values and acceptance decisions are accumulated in float64. Quantized coordinate proposals are accepted only when the realized decoded local objective does not decrease.

## 3. RAM and disk feasibility

The resource model retains the conservative E045 overhead terms:

\[
M_{\mathrm{est},i}
=1.15B_i+256n_i+160m_i+2\cdot2^{30}.
\]

The hard process-RSS ceiling is 80 GB. The usable budget is

\[
M_{\mathrm{budget}}=\min(80\text{ GB},\,0.8A),
\]

where \(A\) is the live available physical RAM reported by the VM. Available RAM must also remain above the protected 8 GiB reserve.

The largest estimate is Great Britain at 75.43 GB. Under the 80% availability rule, the VM must therefore report at least approximately 94.3 GB of available RAM before any factorization begins. The preflight evaluates all ten graphs together and fails closed if even one graph does not fit. It does not start a partial subset, lower a rank, or silently change representation.

The initial disk plan reserves all ten final factors, two copies of the largest current factor for checkpoint/atomic replacement, and 20 GiB of graph/input headroom: approximately 480.49 GB. The live free-space check is mandatory before EVA starts and is repeated before each graph.

The earlier Experiment043 runner PCAG103A-13 reported about 57.3 GB available RAM; that capacity is insufficient for the largest remaining int16 factors under this policy. Experiment046 targets the dedicated action-runner-maxkut / PCAG103A-15 VM. Its actual available RAM and free disk must pass the live preflight; the runner label alone is not evidence of capacity. If the machine reports less than the required budget, the workflow stops before EVA and a higher-memory runner is required.

## 4. EVA solver

- Existing sequential Numba Gauss-Seidel coordinate-ascent method; no Jacobi/GPU substitution.
- One numerical solver thread.
- Seed 2026.
- Angular tolerance \(10^{-3}\).
- Maximum 10,000 sweeps.
- 1,200-second soft target, checked at five-sweep checkpoint intervals.
- Row-scaled int16 factors with float64 accumulation.
- Independent quantized-objective audit, unit-row norm checks, graph/factor SHA-256 checks and strict checkpoint source identity.
- Graphs are processed sequentially in descending estimated memory requirement. A failure is recorded with its checkpoint and does not delete previously completed factors.

The solver does not allocate a full float64 \(n\times p\) reconstruction. The checkpoint and final factor files are retained in the VM's persistent archive, not committed as multi-gigabyte Git objects.

## 5. Rounding protocol

The ten new factors feed the same four methods:

1. GW random hyperplane rounding.
2. Hyperplane Sweep.
3. K-MeansNM.
4. Centroid-HS.

Each graph receives 48 paired starts. Within each graph/start, all four methods use the same initial hyperplane. The frozen stopping protocol is:

- at least 1,000 attempts and 100 seconds, unless an earlier stopping condition applies;
- 100 consecutive non-record attempts for the sweep methods;
- stable assignments for K-MeansNM;
- early stop if the discrete cut reaches the certified edge-count upper bound.

The workflow requests at most 24 workers. The effective worker count is reduced using live RAM, the shared memory-mapped factor and a per-worker graph-memory estimate. One graph matrix job runs at a time on the single designated VM.

The complete design is

\[
10\text{ graphs}\times48\text{ starts}\times4\text{ methods}
=1,920\text{ trajectories}.
\]

Reports include final cuts, cuts at 1,000 attempts and 100 seconds, iteration/event counts, wall time, CPU time, mean with 95% paired-start bootstrap intervals, and median with IQR. Each trajectory and recorded incumbent partition is independently checked against the source graph.

## 6. Literature reference caveat

The Experiment043 source marks the adaptive Table 3 cut as unverified because the paper repeats YouTube dimensions for that row. Experiment046 must not treat the unverified_table3_cut field as a known best or use it as a denominator. For adaptive, reports show absolute cuts and normalize trajectories by the graph's edge count \(m\), explicitly labelled as percentage of edges cut. The other nine graphs retain their recorded Table 3 reference values, with the original caveat that these are literature-reported feasible cuts, not certified global optima.

## 7. VM, Conda and archive isolation

- Runner: action-runner-maxkut, physical computer PCAG103A-15.
- Isolated Conda environment: maxkcut-eva046, created from environment-eva046.yml; other environments are not modified.
- PowerShell is invoked with -NoProfile; the workflow does not call conda activate.
- Persistent archive:
  %USERPROFILE%\maxkcut-archives\experiment046\snap-remaining-ten-mixed-precision-v2.
- The archive is separate from the earlier five-graph E046 prototype and from E045. Large factors and raw trajectories remain on the VM.
- The workflow's concurrency group supersedes obsolete five-graph E046 runs. No merge is authorized.

## 8. Reproduction

Hosted and Windows preflight:

    python -u scripts/experiment046_eva.py test
    python -u scripts/experiment046_rounding.py test
    python -m py_compile scripts/experiment046_eva.py scripts/experiment046_trace.py scripts/experiment046_rounding.py scripts/experiment046_report.py

Factor generation:

    python scripts/experiment046_eva.py factor --archive <persistent-archive> --summary <run-summary>

Rounding for one graph:

    python scripts/experiment046_rounding.py round --graph great-britain --lo 0 --hi 48 --archive <persistent-archive> --output <rounding-output>

Final coverage requires exactly ten complete graphs and 1,920 audited trajectories. Compact summaries, manifests, CSVs and PDFs are uploaded as GitHub Actions artifacts and published to the Experiment046 branch only after full validation. No result is described as complete before the coverage audit passes.
