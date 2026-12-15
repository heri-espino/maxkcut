# Experiment057 — Great Britain full-prescribed-rank hybrid EVA

User authorized a new isolated solve on PCAG103A-13 using GPU memory. This is a single graph SDP-factor experiment, not a restart of E041–E052 and not part of E056. No merge without authorization.

## Method and assumptions
- DIMACS10 great-britain_osm: 7,733,822 vertices, 8,156,517 unweighted edges; frozen Table 3 reference 7,912,861 (Gonzalez-Torres et al., DOI 10.1016/j.rico.2026.100759). Reference is not an upper bound.
- Prescribed rank ceil(sqrt(2(n+1)))=3933; row-scaled Int16 factor with Float32 scales, Float64 local fields and audits. Factor 56.69 GiB; full Float64 226.63 GiB. No dense Gram matrix.
- Reuse exact E050 multicolor hybrid CPU/CUDA implementation, with GPU VRAM used for streamed neighbor vectors and local fields, not as transparent extra system RAM. Existing E050 limit is min(12 GiB, available VRAM minus 2 GiB); memmap provides backing storage. Adaptive CPU/GPU work split; 24 CPU threads requested, bounded by actual logical cores. Preserve original kernels and configuration.
- Five hours of optimization or convergence: min 50 sweeps, angular threshold 0.001 rad or nonnegative gain <=1e-5 over 20 sweeps; 10000-sweep limit; checkpoint every 900 s at completed sweeps. Disk/initialization/audits may add substantial wall time. No rounding or optimality certificate.
- Preflight checks live GPU/RAM/disk, exact machine, environment and signed/unsigned actual CUDA correctness. Fresh factor needs at least 175.06 GiB free disk, plus graph/environment overhead; never delete existing data to meet capacity. No silent CPU-only fallback. Existing validated E047/E048 factor may be reused read-only by E050 if present. Do not assume the old PCBI checkpoint is on this machine.

## Reproduce
New branch experiment057-great-britain-hybrid-eva. Workflow stages hosted-tested source and runs exclusively on the pcag103a-13 label. Use existing isolated CUDA environment if compatible or create a new E057 conda prefix, without upgrading the existing maxkcut environment. Run from repo root:
`python -u scripts/experiment057_great_britain.py factor --archive <durable-archive> --summary <compact-output>`
Durable archive: %USERPROFILE%/maxkcut-archives/experiment057/great-britain-hybrid-v1. Re-run same source/config to resume committed checkpoint; preserve hashes. Do not commit 56.69 GiB arrays. Publish compact receipts and sweep traces under results/snap/experiment057-great-britain-hybrid-eva, with exact local checkpoint locations. If interrupted, inspect last committed state and source identity before continuation.

## Findings and next steps
Pending actual execution. Check preflight, sweep throughput, convergence reason, independent objective and norm audits. Round and score feasible cuts only in a separate authorized phase; do not describe factor objective as a feasible cut or certified SDP upper bound.

## Recovery — original run 49204342348
The first attempt passed live RAM/disk/VRAM checks and CPU/CUDA tests, then failed before factor initialization at E042's strict legacy graph metadata/checksum assertion. E047 adds a storage field absent in the E042 graph specification. Actual legacy metadata and checksum values were not logged, so the exact failing clause is unconfirmed. E057 now permits only storage-field differences in otherwise identical graph specifications, verifies both source and CSR SHA-256 hashes, copies without mutating the legacy archive, and records current metadata. Incompatible/corrupt legacy caches are bypassed; existing mismatched destination files fail closed. The inherited E050 solver, configuration, archive and checkpoint identity are unchanged. Hosted tests exercise compatible, incompatible and corrupted cache cases. The original run produced no E057 checkpoint; any independently existing valid checkpoint is automatically restored by E050. New execution requested on the same machine; current physical runner availability and checkpoint contents remain unverified until live preflight. No merge.

## Final archival status — 2026-12-15
The replacement full-rank run 49358931111 was cancelled at the user's request; no completed, validated full-rank factor or rounding results are available in this repository. E058 rank-100 supersedes this attempt for the current manuscript. Preserve the original source and preflight, and any machine-local checkpoints without modification. Workflow archived inertly under notes/archive/branch-consolidation-2026-12-15/source/experiment057-great-britain-hybrid-eva/.github/workflows; do not dispatch automatically. User authorized integration into main; this is an interrupted attempt, not a successful numerical experiment. No new run.
