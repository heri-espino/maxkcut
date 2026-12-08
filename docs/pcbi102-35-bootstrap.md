# PCBI102-35 provisioning and migration

User requested a clean Conda setup on the new Windows x64 runner on 2026-12-07. This is infrastructure, not a new numerical experiment.

## Routing
Add the unique custom label `pcbi102-35` to runner PCBI102-35 in repository Settings > Actions > Runners. The dedicated workflow matches this label AND checks runner and physical computer names. Do not add it to another VM. Do not move historical workflows by changing only their labels.

## Setup
The bootstrap installs SHA-256-verified Miniforge 26.3.2-3 for the runner account under `%LOCALAPPDATA%\maxkcut-runtime\miniforge3`, with no global PATH or PowerShell profile change. It creates the Python 3.12 CPU environment `envs\maxkcut`, runs the actual E044 and E049 CPU synthetic tests, and optionally creates the E049 CUDA environment if NVIDIA hardware and a working driver are detected. GPU failure is reported separately; never interpret CPU success as CUDA success. No driver installation. No large graph downloads, solver runs, archive deletion, or migration. Existing environments are reused, not silently upgraded. Run from an idle runner; no concurrent research process.

Hardware inventory, package explicit specs and validation status are saved in `%LOCALAPPDATA%\maxkcut-runtime\bootstrap-receipts` and uploaded as an Actions artifact. Numerical archive root is `%USERPROFILE%\maxkcut-archives` under the runner account. Confirm actual paths, disk and RAM before scheduling. The bootstrap uses the E049 branch's exact test sources.

## Existing experiments
- E044/E048 rounding depend on existing SHA-verified factors from other machines. Copy immutable factor archives and completed checkpoint directories only after a stable snapshot; verify SHA-256, source identity and exact software versions. Some older identities include machine and package information; do not bypass them or mix timings from different hardware. Any cross-host resume requires an explicitly audited migration mechanism.
- E049 uses prior E047/E048 factors/checkpoints when available. Do not start a fresh replacement that silently duplicates completed work. Copy and verify existing state before selecting the remaining graphs.
- E049 currently targets PCAG103A-15 with a different label, and E044/E048 retain their old guards. This bootstrap does not change active workflow branches or cancel jobs. A subsequent reviewed migration will update routing, environment discovery and CPU/GPU resource policies.
- No merge without user authorization. Bootstrap success is not verified until the Actions result and receipt are inspected.
