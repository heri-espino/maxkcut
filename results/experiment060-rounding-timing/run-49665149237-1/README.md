# E060 timing results

Amazon, frozen EVA rank 100, 2 methods, 3 timing conditions, 2 repetitions, 10 rounds each. All cuts match the archived prefixes.

| Method | Condition | Scan (ms) | First round (ms) | First improvement (ms) | Ten rounds (ms) |
|---|---|---:|---:|---:|---:|
| gw | original | 0.983 | 28.103 | 28.103 | 242.687 |
| gw | preflight_outside | 0.961 | 28.706 | 28.706 | 249.067 |
| gw | real_graph_warm | 0.922 | 29.797 | 29.797 | 248.112 |
| random-sweep | original | 0.948 | 130.906 | 130.906 | 1261.094 |
| random-sweep | preflight_outside | 0.886 | 128.662 | 128.662 | 1269.544 |
| random-sweep | real_graph_warm | 0.943 | 134.635 | 134.635 | 1281.372 |

Compare original vs preflight_outside to isolate the timing-boundary change, and preflight_outside vs real_graph_warm to estimate warm-up/cache effects. Repeats are not independent graph samples. No change to historical timestamps or terminal statistical analysis.
