# Experiment061 handoff — 2026-12-17

**Status:** a bounded, automatic GitHub Actions **pilot workflow has been triggered by the workflow-file push**; inspect [E061 run 50064639980](https://github.com/heri-espino/maxkcut/actions/runs/50064639980) to determine whether the hosted dataset audit and PCAG103A-15 numerical job actually completed. This file intentionally does **not** claim completion.

Branch: `experiment061-biqmac`. Protocol: [experiment061-biqmac.md](experiment061-biqmac.md). Source: `scripts/experiment061_biqmac.py`. Workflow: `.github/workflows/experiment061-biqmac.yml`. Main and old PRs remain untouched.

Official native Max-Cut archive: `https://biqmac.aau.at/library/tar_files/mac_all.tar.gz`; nine graph families, 178 files. Exclude all `Biq/` QUBO files, the known stray empty `pm1s_40.0` and auxiliary Ising `.matlab` files. Run hosted catalog SHA audit before Windows work. Preserve signed and Gaussian weights and original archive, never round weights to integers.

Pilot runs first lexicographic `g05`, `pm1d`, `t2g` members, 2 starts and all 6 arms (36 expected). Physical Windows runner must have `RUNNER_NAME=action-runner-maxkut` and `COMPUTERNAME=PCAG103A-15`. Durable archive under `%USERPROFILE%\\maxkcut-archives\\experiment061\\biqmac-native-maxcut-v1`. Artifact names `e061-validated-official-input` and `e061-pilot-receipts-1` (90-day retention). Verify actual run and job conclusions, exact receipt coverage, graph/factor hashes and signed cut audit before expanding.

**Next:** check run logs; fix any issues in an isolated new commit, never overwrite successful raw checkpoints; audit publication reference table and certified-vs-feasible statuses, then implement sharded resumable 178 x 30 x 6 full run. Do not launch full campaign until pilot validation. GitHub connector does not expose a new workflow-dispatch endpoint, so workflow is push-triggered. Do not merge without user authorization.
