# Response-chain latency breakdown (DESIGN 16.E; descriptive)

Seconds relative to the labelled attack start, detected attacks only (median; negative: the incident began before the label). Central: GRAD-RL v2.1 chain (`live`); Split-Fusion+Inv: matched operating point m*, mean of the per-seed medians (range).

| step | Central (n) | Split-Fusion+Inv (n, mean over seeds) |
|---|---|---|
| incident start | 0.0 (31) | -0.4 [-2, 0] (30.6) |
| alarm | 9.0 (31) | 5.5 [2, 7] (30.6) |
| alert | 83.0 (31) | 50.5 [21, 64] (30.4) |
| response | 43.0 (31) | 7.0 [5, 11] (30.4) |
| autonomous | 43.0 (31) | 9.0 [5, 18] (30.4) |
| human gate | 66.5 (8) | 577.8 [253, 1155] (4.6) |
| incident to response | 43.0 (31) | 21.9 [6, 42] (30.4) |

Processing time per decision (development machine, includes explanation): Central p50 4.7 ms, p99 10.7 ms; Split-Fusion+Inv p50 14.3 ms, p99 58.9 ms (mean over seeds).
