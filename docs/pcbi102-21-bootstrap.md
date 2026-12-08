# PCBI102-21 runner bootstrap (2026-12-08)

Runner 24, Windows x64, custom label pcbi102-21, user reports idle and Conda already installed. Preserve existing Conda base and all old VM archives. This is infrastructure, not a numerical experiment.

The workflow uses a hosted Linux job to sparse-checkout only source, scripts, configs and environment specification, then uploads that bundle. The targeted Windows job downloads it, checks runner and physical machine name, and runs the provisioning script. No Git executable on Windows is needed. The previous PCBI102-35 bootstrap run 47953380927 eventually acquired runner 23 but spent 35 minutes downloading/extracting the entire repo via REST fallback, then failed on git rev-parse HEAD. No Conda installation occurred in that job.

Discover existing conda.exe via CONDA_EXE, PATH and standard Anaconda/Miniconda/Miniforge roots. Create independent prefixes under %LOCALAPPDATA%\maxkcut-runtime\envs (maxkcut, optionally maxkcut-eva049). Use only conda-forge via --override-channels, no defaults-channel acceptance required, no base changes. CPU and GPU validation use the exact source commit and actual E044/E049 test drivers. GPU failure is recorded separately. No drivers installed. Hardware, explicit environment specs and validation status uploaded to Actions. CPU success is not evidence of GPU success.

No production solver or graph download, no checkpoint migration, no historical workflow cancellation, no branch merge. Before E049 routing, inspect disk and RAM, exact CUDA validation, historical factor provenance and remaining graph coverage; do not silently recompute completed old-VM results. The bootstrap receipt records the source commit from GITHUB_SHA instead of requiring Git on the VM.

## Initial PCBI102-21 attempt
Run 48159138441 passed source staging, runner assignment, physical-machine guard and artifact digest checks, but failed before any Conda command because a malformed commit SHA regex and duplicated script body caused PowerShell parser errors. Fix 2250aab restores the single script body; hosted PowerShell AST parsing is now a mandatory gate before the Windows job. No packages were installed in that failed run.
