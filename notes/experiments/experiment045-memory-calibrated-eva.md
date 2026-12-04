# Experiment045 — memory-calibrated common-rank EVA factors

**Status:** infrastructure revision v2 is under verification. Run [47367494567](https://github.com/heri-espino/maxkcut/actions/runs/47367494567) passed hosted tests, the exact runner/physical-machine guard, and repository checkout. The isolated Conda environment was created from `environment-eva045.yml`, its Windows numerical preflight passed, and sequential EVA factorization has started. No factor result has yet been independently verified.

## Objective

Compute one additional EVA factor for each of the five graphs used in Experiment044: Amazon, DBLP, Delaunay n21, RGG n2 21, and YouTube. Use one common embedding dimension across all five graphs so later rounding comparisons are rank-matched. This is a factor-generation experiment only; no rounding trajectories are run here.

The rank is not fixed arbitrarily at 1,000. It is selected once as the largest common integer rank that satisfies the measured RAM and disk constraints for every graph. The selected rank is frozen in the persistent runner archive and cannot be silently reduced on resume.

## Rank and memory rule

For a graph with \(n\) vertices and rank \(p\), the float64 factor requires

\[
B_{\mathrm{factor}}(n,p)=8np\text{ bytes}.
\]

The conservative working-memory estimate reuses the E042 resource model:

\[
M_{\mathrm{est}}(n,m,p)
=\left\lfloor1.15(8np)\right\rfloor
+256n+160m+2\cdot2^{30}.
\]

At preflight, let \(A\) be the currently available physical memory. The estimated RAM budget is

\[
M_{\mathrm{budget}}=\min(40{,}000{,}000{,}000,\ 0.8A).
\]

For all five graphs, the disk estimate reserves one final factor checkpoint per graph, one additional temporary checkpoint for atomic replacement, and 20 GiB for graph inputs and operational headroom:

\[
D_{\mathrm{est}}(p)
=\sum_{i=1}^{5}8n_ip
+\max_i(8n_ip)
+20\cdot2^{30}.
\]

The selected rank is

\[
p^\star=\max\left\{p\in\mathbb{N}:
M_{\mathrm{est}}(n_i,m_i,p)\le M_{\mathrm{budget}}\ \forall i,\quad
D_{\mathrm{est}}(p)\le D_{\mathrm{free}}
\right\}.
\]

The code uses integer binary search and records exact byte counts. With 47,000,000,000 bytes available and sufficient disk, the RAM constraint gives **\(p=1,689\)**; RGG n2 21 is the limiting instance. The actual runner measurement and free disk determine the frozen rank. At this illustrative rank, the aggregate disk estimate is approximately 130.6 GB. If the machine reports a lower available-memory value or insufficient disk, the selected rank may differ.

The process has a hard 40 GB RSS ceiling and stops if system-available RAM falls below the protected 8 GiB reserve. The sweep callback records process RSS and system-available RAM. The estimator is a planning model, not a substitute for live memory guards.

## Numerical protocol

- Solver: existing E042 sequential Numba EVA implementation; no solver algorithm changes.
- One process and one numerical thread; graphs are factored sequentially, largest estimated-memory graph first.
- Float64; seed 2026; angular tolerance \(10^{-3}\); maximum 10,000 sweeps.
- Soft elapsed-time target: 1,200 seconds, checked at checkpoint boundaries; an individual sweep/checkpoint may overrun it.
- Atomic EVA checkpoints every five sweeps, including the RNG state.
- Final objective is independently recomputed using the chunked sparse objective; factor shape, finiteness, and unit row norms are checked.
- Existing E041 graph inputs may be reused only after SHA verification; otherwise the sparse SuiteSparse MATLAB source is downloaded and converted without densifying.
- MATLAB v5 and v7.3 sparse loaders are covered by synthetic tests.
- No automatic rank reduction, float32 fallback, alternate solver, or silent solver substitution is allowed.

## Windows VM provisioning

The runner already has Miniconda installed. The workflow uses that installation; it does not install another Conda distribution.

Run 47365213293 failed before checkout. Its PowerShell startup profile attempted to activate a stale environment named \`analisis-textos\`, which does not exist on this VM. No repository checkout, environment creation, or EVA computation occurred in that attempt.

Revision v2 addresses this explicitly:

1. Every Windows PowerShell step uses \`-NoProfile\`, preventing the stale user profile from running.
2. The workflow checks both runner name \`action-runner-maxkut\` and physical computer \`PCAG103A-15\`.
3. \`actions/checkout\` downloads the required repository source, scripts, configuration, and environment specification into the runner workspace; it does not touch a user worktree.
4. The workflow creates the isolated Conda environment \`maxkcut-eva045\` from [\`environment-eva045.yml\`](../../environment-eva045.yml), using the existing Miniconda installation.
5. The environment contains Python 3.12, NumPy, SciPy, Numba, threadpoolctl, psutil, and h5py. The other Conda environments are not modified.
6. The workflow runs the MATLAB v5/v7.3 loader tests, Numba checkpoint smoke test, and numerical preflight before starting any graph factor.
7. The explicit Conda package manifest is saved in the persistent archive for reproducibility.

The workflow never calls \`conda activate\`; it invokes the dedicated environment's absolute \`python.exe\`. This also avoids the broken PowerShell activation hook. The numerical job requires the custom runner label \`eva-memory-64gb\`.

Experiment044 remains assigned to PCAG103A-13. Experiment045 uses a separate concurrency group and persistent archive:

\`%USERPROFILE%\\maxkcut-archives\\experiment045\\snap-memory-calibrated-eva-v2\`.

## Outputs and reproducibility

The full compressed \`eva.npz\` factors, graph inputs, and sweep logs remain in the persistent archive on \`action-runner-maxkut\`. Only compact manifests, graph hashes, EVA diagnostics, and sweep telemetry are committed under:

\`results/snap/experiment045-memory-calibrated-eva/run-<RUN_ID>/\`.

The factor SHA-256, source identity, environment specification hash, software versions, runner identity, rank-selection record, graph CSR hash, sweep count, objective, convergence state, elapsed time, peak RSS, and minimum available RAM are recorded. No large factor arrays are uploaded as GitHub artifacts or committed to Git.

Reproduce the source tests with:

\`\`\`bash
python scripts/experiment045_eva.py test
python -m py_compile scripts/experiment045_eva.py scripts/experiment042_snap.py scripts/experiment042_eva.py
\`\`\`

Create the isolated Windows environment manually, if needed, from the repository root:

\`\`\`powershell
conda env create --file environment-eva045.yml
\`\`\`

The self-hosted workflow performs the hardware/Conda preflight and sequential factorization. Reruns reuse only byte-verified completed factors and compatible atomic checkpoints. A changed code/environment identity or changed frozen rank fails closed.

## Interpretation and limits

A memory-maximized common rank is a resource-constrained experimental choice, not a theorem that the resulting factor is optimal or that a larger rank necessarily improves the discrete cut. EVA is a nonconvex factorized optimization; the resulting objective is a primal feasible value, not a certified SDP upper bound. No Max-Cut quality claims are made until the factors are used in a separately specified rounding comparison.
