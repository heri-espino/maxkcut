# Experiment046 — recommended-rank mixed-precision EVA and rounding

**Status (2026-12-04):** the first hosted validation failed on an overly strict float32-scale objective comparison. The objective kernel was corrected to multiply decoded coordinates before summation; hosted validation then passed on run [47383989005](https://github.com/heri-espino/maxkcut/actions/runs/47383989005). Its factor job is queued for action-runner-maxkut, which is still occupied by Experiment045. A later source/test revision is queued as run [47384800829](https://github.com/heri-espino/maxkcut/actions/runs/47384800829). No Experiment046 EVA factorization or rounding result is claimed yet.

## Objective

Compute the recommended embedding dimension separately for each of the five SNAP/DIMACS10 graphs, using

\[
p_i=\left\lceil\sqrt{2(n_i+1)}\right\rceil.
\]

Then run the same four rounding methods and 48 paired starts on those new factors. This replaces an arbitrary common dimension with the graph-specific recommended dimension. EVA factors are computed once and retained on the same Windows VM that performs rounding, avoiding multi-gigabyte inter-runner transfers.

## Frozen graph/rank/precision plan

| Graph | Vertices \(n\) | Recommended \(p\) | Storage |
|---|---:|---:|---|
| Amazon | 334,863 | 819 | float64 |
| DBLP | 317,080 | 797 | float64 |
| Delaunay n21 | 2,097,152 | 2,049 | row-scaled int16 |
| RGG n2 21 | 2,097,152 | 2,049 | row-scaled int16 |
| YouTube | 1,134,890 | 1,507 | float64 |

The precision split is explicit and recorded in configs/experiment046-snap.json. Amazon, DBLP and YouTube fit the conservative float64 working-memory model. Delaunay and RGG do not fit the same model at their recommended rank, so only those two use the compact representation. There is no silent rank reduction or automatic precision fallback.

## Row-scaled int16 representation

For a unit vector \(y_i\in\mathbb R^p\), define

\[
a_i=\max_j|y_{ij}|,\qquad
q_{ij}=\operatorname{round}\left(32767\frac{y_{ij}}{a_i}\right),
\qquad
s_i=\frac{1}{\|q_i\|_2}.
\]

Store \(q_i\) as int16 and \(s_i\) as float32. Reconstruct the represented unit vector as

\[
\widehat y_i=s_iq_i,\qquad \|\widehat y_i\|_2=1
\]

up to float32 scale rounding. The row scale is strictly positive.

The representation costs \(2np+4n\) bytes, versus \(8np\) bytes for float64. At the two largest graph dimensions, each int16 factor is approximately 8.60 GB. The five final factors together are approximately 35.10 GB. The disk planner reserves all remaining final factors, two current-factor checkpoint copies for atomic replacement, and 20 GiB of graph/input headroom.

## EVA numerical method

- Solver: existing E042 sequential Numba coordinate-ascent method for float64 graphs; Experiment046 sequential Numba Gauss-Seidel kernel for row-scaled int16 graphs.
- One process and one numerical thread on action-runner-maxkut / PCAG103A-15.
- Seed 2026, angular tolerance \(10^{-3}\), at most 10,000 sweeps, 1,200-second soft target, checkpoints every five sweeps.
- For int16 graphs, local fields, norms, dot products, objective values and acceptance decisions accumulate in float64. Each coordinate update is quantized, then accepted only if its realized decoded local objective does not decrease.
- The quantized objective is independently audited with a separate chunked COO implementation. Unit-row norms, factor shapes, finiteness, source identity and SHA-256 hashes are verified.
- Checkpoints include RNG state and exact solver/source identity. Resume refuses incompatible checkpoints.
- The solver does not allocate an \(n\times p\) float64 reconstruction for int16 graphs.

For row-scaled int16 factors, a positive row scale cancels from hyperplane signs and line-sweep event angles:

\[
\operatorname{sign}(\widehat y_i^\top r)
=\operatorname{sign}(q_i^\top r),\qquad
\frac{\widehat y_i^\top r}{\widehat y_i^\top v}
=\frac{q_i^\top r}{q_i^\top v}.
\]

Therefore GW, hyperplane-sweep projections and K-MeansNM assignments can use the int16 matrix directly. Centroid sums cannot discard the row scale; they are decoded as \(\sum_i s_iq_i\) in bounded row blocks. No full float64 factor is materialized.

## Resource model

For storage size \(B_i\), the E045 conservative memory estimate is retained:

\[
M_{\mathrm{est}}(n_i,m_i,p_i)
=1.15B_i+256n_i+160m_i+2\cdot2^{30}.
\]

The live RAM budget is

\[
M_{\mathrm{budget}}=\min(40\text{ GB},0.8A),
\]

where \(A\) is the VM's measured available physical RAM. The process has a hard 40 GB RSS ceiling and stops if available system RAM falls below 8 GiB. With the illustrative 47,000,000,000-byte available-RAM measurement, the expected estimated working sets are:

| Graph | Storage | Estimated working RAM |
|---|---|---:|
| Amazon | float64 | 4.90 GB |
| DBLP | float64 | 4.72 GB |
| Delaunay n21 | row-scaled int16 | 13.58 GB |
| RGG n2 21 | row-scaled int16 | 14.90 GB |
| YouTube | float64 | 18.65 GB |

These are planning estimates, not observed peaks. The workflow records actual peak RSS, minimum available RAM, disk free space, sweep count and elapsed time. If the live budget is insufficient, the job fails closed rather than changing the rank or precision.

## Rounding protocol

The new factors feed four methods:

1. GW random hyperplane rounding.
2. Hyperplane Sweep.
3. K-MeansNM.
4. Centroid-HS.

Each graph receives 48 starts. For a given graph/start, all four methods share the same initial hyperplane. The search protocol retains the validated E044 settings: up to 1,000 attempts and 100 seconds, with earlier stopping on certified optimum, stable K-MeansNM assignments, or 100 consecutive non-record attempts. The workflow requests at most 24 workers; the script reduces this according to live RAM, the shared memory-mapped factor, graph size and per-worker memory estimates.

The full design contains \(5\times48\times4=960\) trajectories. The report records cuts at 1,000 attempts and 100 seconds, final best cuts, iteration counts, wall and CPU times, mean with graph-bootstrap 95% confidence intervals, and median with IQR. Each result is checked against the published reference cut where available.

## VM and execution isolation

- Runner: action-runner-maxkut, physical computer PCAG103A-15, custom label eva-memory-64gb.
- Conda: use the VM's existing Miniconda installation; create a separate maxkcut-eva046 environment from environment-eva046.yml.
- Every Windows step uses -NoProfile; no conda activate call is made, avoiding the stale analisis-textos profile activation issue.
- Experiment046 uses a separate persistent archive:
  %USERPROFILE%\maxkcut-archives\experiment046\snap-recommended-mixed-precision-v1.
- EVA and rounding run on the same VM so the factors remain local and memory-mapped. Rounding matrix jobs are serialized on the single runner; each job may use up to 24 worker processes subject to its RAM guard.
- Experiment045 remains an independent float64 memory-calibration run on the same runner. Experiment044 remains on PCAG103A-13; it is not modified by Experiment046.

## Reproduction and outputs

Hosted checks:

    python -u scripts/experiment046_eva.py test
    python -u scripts/experiment046_rounding.py test
    python -m py_compile scripts/experiment046_eva.py scripts/experiment046_trace.py scripts/experiment046_rounding.py scripts/experiment046_report.py

Factor generation:

    python scripts/experiment046_eva.py factor --archive <persistent-archive> --summary <run-summary>

One graph's rounding:

    python scripts/experiment046_rounding.py round --graph rgg_n_2_21 --lo 0 --hi 48 --archive <persistent-archive> --output <rounding-output>

Large factors, checkpoints and full per-method trajectories remain in the runner's persistent archive. GitHub artifacts contain compact factor manifests, rounding summaries and report outputs; no multi-gigabyte factor is committed to Git.

## Interpretation and next steps

The 16-bit representation is a storage/quantization scheme, not a claim that EVA is solved exactly in integer arithmetic. The represented vectors are reconstructed with positive row scales; local computations use float64 and the accepted coordinate updates are checked against the realized quantized vectors. The experiment tests whether this mixed representation preserves sufficient continuous objective quality and rounding performance at the recommended rank.

Next: complete the live VM preflight; record the actual resource plan; compute and verify all five factors; run the 960 paired trajectories; generate the confidence-interval/IQR dashboards and numerical appendix. No cut-quality conclusion is made before those checks finish.
