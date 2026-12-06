# Experiment047 — recovery of run 47450244994 (2026-12-05)

The Windows Conda and numerical preflights passed. Completed factor receipts: rgg_n_2_22 (p=2897, objective 19626742.066106677, 20 sweeps, SHA 98d9225556811582f4a2c83ff02b1d463e1fa01468142907c0dbf32d42756615); liveJournal (p=2828, objective 23282824.870238185, 20 sweeps, SHA 4b91a046ebaa5a30478726f5c5027e8c8adf6fd8f4b3eca2b54c47007e7d6ec2); M6 (p=2647, objective 7638067.3601649385, 35 sweeps, SHA 3d96dd914231289c7f0af7194b2e8876eb25b54f97c9a7750eac3770935aca59). Artifact 15907602705 contains compact manifests; full factors remain on PCAG103A-15. Adaptive failed at working-set trim because a Linux-only `import ctypes.util` made `ctypes` a local variable in Python. Available RAM then fell from ~57.8 GB to ~29.8 GB, triggering six protective RAM rejections; M6 subsequently succeeded. The memory retention mechanism is inferred, not directly measured. No rounding ran because factor stage was incomplete.

Recovery: fix the scoping bug and explicitly exercise the trim path in preflight. Execute one graph per child process, including existing-factor verification, and poll live RAM for up to 180 seconds between graphs without relaxing caps or rank. Preserve exact original EVA source blob (82ef589) at scripts/experiment047_eva_82ef589.py.txt; compatibility accepts only its LF/CRLF SHA-256 and otherwise exact source/environment identity. Original completed receipts and factors are not rewritten; graph and factor SHA and unit-row checks must pass. An interrupted uncommitted graph restarts from its fixed seed; a valid old checkpoint is accepted only after exact remaining identity checks, with prior source identity recorded in new factor metadata. No changes to numerical kernels, config, stopping rule, rank, storage, or VM. New run must pass hosted and Windows tests; all 10 factors and 1,920 audited rounding trajectories remain required. No merge. Rounding completion and runtime are unverified.

**Status (2026-12-04):** The first Windows API repair is committed in 4435fadb. Hosted validation passed on [run 47450055994](https://github.com/heri-espino/maxkcut/actions/runs/47450055994), but the self-hosted job failed at checkout because cone-mode sparse checkout treated the environment YAML file as a directory; no Conda or EVA stage ran. The workflow now uses non-cone, anchored sparse-checkout patterns in all four checkout steps (commit 82ef589). New run [47450244994](https://github.com/heri-espino/maxkcut/actions/runs/47450244994) is in progress. The Windows API fix enforces a 40 GB per-process working-set maximum with a positive minimum and the correct 0x4 flag, verifies the applied settings, and keeps 32 GB as the separate soft trim threshold. E045 completed all five factors; E046 was rejected by its 64 GB estimated memory requirement on the current VM. No E047 factorization or rounding results are claimed.

## 1. Objective and scope

Experiment047 is the 40 GB execution variant of Experiment046. It preserves every graph's recommended embedding dimension and all ten previously unsolved graphs. The five graphs already completed in Experiment043 are not recomputed:

- Amazon
- DBLP
- Delaunay n21
- RGG n2 21
- YouTube

The ten graphs in this experiment are adaptive, AS365, great-britain, hugetrace-00000, hugetric-00000, hugetric-00010, liveJournal, M6, NLR and rgg_n_2_22.

For each graph with \(n\) vertices, the embedding dimension is frozen at

\[
p(n)=\left\lceil\sqrt{2(n+1)}\right\rceil.
\]

**Rank is not a memory-tuning parameter in E047.** The code tests every graph against its exact prescribed rank and fails if that rank cannot be represented or the memory/disk preflight does not pass. No graph is silently dropped and no lower-rank fallback is permitted.

## 2. Why this is not simply IEEE float16

A coordinate stored as IEEE binary16 (float16) uses two bytes. The existing E046 row-scaled signed-int16 representation also uses two bytes per coordinate, plus one small float32 scale per vertex. Converting the current factor to IEEE float16 would therefore not halve its storage again.

E047 retains the more suitable row-scaled 16-bit representation:

\[
q_{ij}=\operatorname{round}\left(32767\frac{y_{ij}}{a_i}\right),\qquad
s_i=\frac{1}{\|q_i\|_2},\qquad
\widehat y_{ij}=s_iq_{ij},
\quad a_i=\max_j|y_{ij}|.
\]

Here \(y_i\) is a unit row of the EVA embedding, \(q_i\) is stored as int16, and \(s_i\) is stored as float32. EVA local fields, norms, dot products, objective values and acceptance decisions accumulate in float64.

For a positive row scale \(s_i\),

\[
\operatorname{sign}(\widehat y_i^\top r)
=\operatorname{sign}(q_i^\top r).
\]

The scale also cancels in the hyperplane-sweep event ratio. Thus GW signs and exact sweep event angles can use the compact rows without reconstructing an \(n\times p\) float64 matrix. K-Means assignments are also invariant to a positive row-wise scale; centroid sums decode the scale in bounded blocks.

This representation uses the same two bytes per coordinate as float16 while using the signed integer range across each normalized row. It is a quantized 16-bit factor, not a claim that int16 and IEEE float16 have identical rounding behavior.

## 3. Out-of-core factor storage

The previous E046 implementation allocated the entire int16 factor as a resident NumPy array and serialized a full-size checkpoint copy. That made the largest factor incompatible with the 40 GB process limit even though the coordinates were already 16-bit.

E047 changes the memory architecture:

- factor_q16.npy is created with numpy.lib.format.open_memmap and remains the persistent working and final factor.
- factor_scale.npy is a memory-mapped float32 vector.
- EVA initialization, row validation, sweep execution and objective audits use bounded row blocks.
- The Numba Gauss-Seidel sweep processes at most 32,768 rows per Python/kernel block and checks live RSS and available RAM between blocks.
- Windows receives an enforced per-process working-set maximum of 40,000,000,000 bytes (40 GB), set with a positive 1 MiB minimum and QUOTA_LIMITS_HARDWS_MAX_ENABLE (0x4), then read back and verified with GetProcessWorkingSetSizeEx. The 32,000,000,000-byte (32 GB) value remains a separate soft trim threshold; the RSS monitor also fails closed above 40 GB. This per-process cap is complemented by the aggregate RAM-aware worker planner and protected system-available-RAM reserve.
- The process stops if system-available RAM falls below the protected 8 GiB reserve.
- Rounding projections are blockwise. No full-matrix vectors-times-direction operation is allowed to materialize a full float64 conversion of the factor.
- Each rounding worker memory-maps the same factor. The worker planner counts the shared factor cache once and budgets each worker's graph/projection arrays separately.

The memory map is file-backed: its virtual shape is the full \(n\times p\) matrix, but all pages need not be resident simultaneously. The Windows working-set cap and live memory checks are the controls on resident memory. This does not promise that disk paging is free; actual factorization time will be measured and reported.

## 4. Frozen dimensions and storage sizes

The on-disk factor size is

\[
B_i=2n_ip_i+4n_i
\]

bytes: int16 coordinates and one float32 row scale per vertex.

| Graph | Vertices \(n\) | Edges \(m\) | Full rank \(p\) | Factor storage |
|---|---:|---:|---:|---:|
| adaptive | 6,815,744 | 13,624,320 | 3,693 | 50.37 GB |
| AS365 | 3,799,275 | 11,368,076 | 2,757 | 20.96 GB |
| great-britain | 7,733,822 | 8,156,517 | 3,933 | 60.87 GB |
| hugetrace-00000 | 4,588,484 | 6,879,133 | 3,030 | 27.82 GB |
| hugetric-00000 | 5,824,554 | 8,733,523 | 3,414 | 39.79 GB |
| hugetric-00010 | 6,592,765 | 9,885,854 | 3,632 | 47.92 GB |
| liveJournal | 3,997,962 | 34,681,189 | 2,828 | 22.63 GB |
| M6 | 3,501,776 | 10,501,936 | 2,647 | 18.55 GB |
| NLR | 4,163,763 | 12,487,976 | 2,886 | 24.05 GB |
| rgg_n_2_22 | 4,194,304 | 30,359,198 | 2,897 | 24.32 GB |

The ten factors require approximately 337.28 GB of persistent storage. The initial disk preflight requires the complete remaining factor set plus a 20 GiB graph/input/operational reserve: approximately 358.76 GB free. There is no second full-size NPZ checkpoint copy.

## 5. RAM model and fail-closed preflight

Configuration:

- Hard per-process RSS / Windows working-set maximum: 40,000,000,000 bytes.
- Soft process RSS trim target: 32,000,000,000 bytes.
- Maximum mapped-factor resident cache budget: 24,000,000,000 bytes.
- Usable planning budget: \(\min(40\text{ GB},0.8A)\), where \(A\) is live available RAM.
- Protected system-available RAM reserve: 8 GiB.

The estimated resident working set is

\[
M_{\mathrm{est},i}
=
\min(B_i,24\text{ GB})
+256n_i+160m_i+2\cdot2^{30}.
\]

At the previously reported \(A=47\) GB, the usable planning budget is 37.6 GB. The model estimates the largest resident requirement at approximately 32.08 GB (rgg_n_2_22); all ten full recommended ranks fit the model. These are planning estimates, not measured execution results. The live RSS and available-RAM monitors remain authoritative.

If the actual VM reports insufficient RAM, insufficient disk, failure to set the Windows working-set limit, or an RSS/reserve breach, the factor stage stops before continuing. It does not lower rank or switch to a lower-precision representation without a new experiment.

## 6. Checkpoint and interruption semantics

The factor files themselves are the persistent working state. A small atomic JSON receipt stores source identity, graph/rank identity, sweep count, objective, RNG state and whether a sweep is in progress.

At the start of a sweep, the receipt is marked in_progress. At each five-sweep checkpoint, the memory maps are flushed and the JSON receipt is atomically committed as complete. If a process is interrupted while a sweep is in progress, the current graph's uncommitted memmap is reinitialized from the frozen seed on resume. This is intentional: it prevents partially modified rows from being mistaken for the last completed checkpoint. Factors for previously completed graphs are retained and independently verified.

The factor identity includes the configuration, environment specification, EVA source files, graph CSR hash, rank, seed and tolerance. An incompatible identity fails closed.

## 7. EVA and rounding protocol

EVA:

- Existing sequential Numba Gauss-Seidel coordinate-ascent solver.
- One solver thread; seed 2026.
- Angular tolerance \(10^{-3}\).
- Maximum 10,000 sweeps.
- 1,200-second soft target, checked at checkpoint boundaries.
- Float64 local-field/objective accumulation with row-scaled int16 storage.
- Independent objective, unit-row, source-identity and factor SHA-256 audits.

Rounding reuses each of the ten completed factors and compares four methods:

1. GW random hyperplane rounding.
2. Hyperplane Sweep.
3. K-MeansNM.
4. Centroid-HS.

There are 48 paired starts per graph, shared initial cuts across methods, at most 24 memory-aware workers, at least 1,000 attempts and a 100-second joint horizon, with 100-stagnation, stable-assignment and certified-optimum stopping conditions. The complete design is

\[
10\times48\times4=1,920\text{ trajectories}.
\]

Reports retain mean and 95% paired-start bootstrap intervals, median and IQR, final cuts, 1,000-attempt and 100-second cuts, attempts/events, wall time, CPU time, and independent cut audits.

## 8. Windows VM, Conda and archive

- Runner: action-runner-maxkut, physical machine PCAG103A-15.
- Isolated Conda environment: maxkcut-eva047, created from environment-eva047.yml using the Miniconda already installed on the VM.
- PowerShell runs with -NoProfile; the workflow does not call conda activate or alter other environments.
- Persistent archive: %USERPROFILE%\maxkcut-archives\experiment047\snap-remaining-ten-40gb-outofcore-v1.
- Factors and raw trajectories remain in the persistent VM archive; only compact manifests and reports are uploaded/published.
- Experiment046 is preserved unchanged as the higher-memory full-rank variant for a later machine with sufficient RAM. E047 is the separate 40 GB out-of-core implementation.

## 9. Reproduction and status

Hosted validation:

    python -u scripts/experiment047_eva.py test
    python -u scripts/experiment047_rounding.py test
    python -m py_compile scripts/experiment047_eva.py scripts/experiment047_trace.py scripts/experiment047_rounding.py scripts/experiment047_report.py

The workflow must also pass the Windows numerical preflight before it can start any factor. The current hosted validation run is [47397473956](https://github.com/heri-espino/maxkcut/actions/runs/47397473956). E045 run [47367494567](https://github.com/heri-espino/maxkcut/actions/runs/47367494567) is still using the designated VM; E047's self-hosted factor job must wait for it to finish.

No numerical EVA or rounding findings are claimed until the ten factor manifests and 1,920 trajectory audits are complete. Do not merge without authorization.
