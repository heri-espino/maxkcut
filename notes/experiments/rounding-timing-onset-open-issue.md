# Open timing issue: G-set versus SNAP rounding onset

Status: **partially investigated; no universal cause established** (2026-12-15). Author observed the G-set median begins improving near 10^-5 s while SNAP improvement is visible closer to 10^-1 s. Do not interpret the onset difference as a difference in clock origin or as a measured overhead correction. Do not launch a new campaign without authorization.

## Verified evidence

- E038 six-method driver `scripts/experiment038_hs96.py`, function `trace`: both the initial incumbent and wall clock zero are recorded after preparation and initial cut construction. For HS/CHS and parallel sweeps the relevant kernels are warmed on the real graph before the clock starts. Cumulative wall time is measured with perf_counter_ns immediately before the post-initial loop and recorded at completed rounds.
- E058 driver `scripts/experiment058_rounding.py`, functions `run` and `run_path`: initial cut and zero elapsed time are likewise recorded before the search. However, the unit-weight certification scan `np.all(a.data==1)` is performed after starting the timer and before the first proposal. Warm-up uses a small test graph, not the same real-graph sweep warm-up as E038. Checkpoint writes are excluded by resetting the accumulated clock. The duration of the certification scan was not separately recorded.
- E058 SNAP graphs span 317,080–7,733,822 vertices and 925,872–34,681,189 edges. Larger graph operations, memory traffic, different projection/scoring implementations and warm-up policies may contribute to a genuine difference in time to first improvement. The relative contributions have not been measured.
- In the archived G-set reporting CSV, the first positive grid coordinate (1 ns) is a reporting coordinate, not a measured iteration completion. Its first observed median increases on the reporting grid are:

| Method | First increased median (s) |
|---|---:|
| GW | 0.000038041 |
| KMeansNM | 0.000102049 |
| HS | 0.000213910 |
| CHS | 0.000213910 |
| PHS32 | 0.000999671 |
| PHS96 | 0.001852285 |

- The SNAP benchmark uses the union of observed completed-round timestamps; its earliest positive coordinate is approximately 0.0286 s (previous audit). A first positive timestamp is not necessarily a first median improvement. The visual onset around 0.1 s is an observation, not an audited per-method latency.
- Both plots retain the initial median at t=0 (G-set 90.54982817869416%, SNAP 100.00772655357866%). On the common logarithmic display [10^-5,10^3] s, the known initial incumbent is carried forward before the first completion. This does not change recorded times.

## Interpretation and next action

The clock origins agree conceptually, but timed work and reporting grids differ. There is no demonstrated timer-unit conversion error or evidence that SNAP waits until 0.1 s to start computing. The current evidence cannot isolate the cause of the several-order-of-magnitude difference in visible onset. A strict comparison would require a separately authorized rounding-only experiment using frozen factors, common real-graph warm-up and preflight outside the timer, identical timing boundaries and logging policy, and per-round completion and first-improvement measurements. Report first-operation latency separately from time to first improvement; use a common reporting grid, preserve true zero-time initial incumbents, and retain all historical data. Do not subtract guessed offsets, shift timestamps, or infer cross-cohort speedup ratios. Terminal Wilcoxon results for the archived cuts remain unchanged.

Sources at inspected commit 5fe84a705616aae8766820e40c38547b811d91c4: [E038 driver](https://github.com/heri-espino/maxkcut/blob/5fe84a705616aae8766820e40c38547b811d91c4/scripts/experiment038_hs96.py), [E058 driver](https://github.com/heri-espino/maxkcut/blob/5fe84a705616aae8766820e40c38547b811d91c4/scripts/experiment058_rounding.py), [G-set wall CSV](https://github.com/heri-espino/maxkcut/blob/5fe84a705616aae8766820e40c38547b811d91c4/papers/applied-soft-computing/generated/wall-curves.csv), [E058 trajectory manifest](https://github.com/heri-espino/maxkcut/blob/5fe84a705616aae8766820e40c38547b811d91c4/results/snap/experiment058-rank100/run-49432165957-1/e058-receipts-1/six-method-pilot/manifest.json). Related: [E059 notes](experiment059-wilcoxon.md).

**E060 follow-up (completed):** [Verified timing results](https://github.com/heri-espino/maxkcut/tree/f9ee19d0947a07ba13543b0bec4d7d770af6b7ef/results/experiment060-rounding-timing/run-49665149237-1). On Amazon, original / preflight-excluded / real-graph-warm first-round medians were 28.103 / 28.706 / 29.797 ms (GW), 130.907 / 128.662 / 134.635 ms (HS); original scan approximately 1 ms. All 12 ten-round prefixes exactly reproduced historical cuts. Neither tested overhead accounts for the orders-of-magnitude difference on this instance; graph size, computation, implementation and reporting differences remain plausible. One graph, two methods and two repeats per condition do not establish a universal cause. Author approved keeping measured timestamps and common positive-log [1e-5,1e3] seconds; paper now explains early G-set onset, longer SNAP trajectories, zero-time incumbent retention, display limits and dashed G-set retention. No full rerun or merge.

