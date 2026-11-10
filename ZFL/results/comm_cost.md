# Communication cost (DESIGN 8.5), SWaT 2015

float32, no compression or protocol overhead. Train windows 80475 (stride 5), val 14199, batch 512; zone tags {'Z1': 4, 'Z2': 6, 'Z3': 9, 'Z4': 4, 'Z56': 13}; conduit signals 7 floats/s.

## Operation (per day)

| variant | bytes / day | floats / s |
|---|---|---|
| B0 | 12.4 MB | 36 |
| B1 | 3.5 MB | 10 |
| B2 | 5.9 MB | 17 |
| M | 31.4 MB | 91 |
| M+inv | 33.9 MB | 98 |
| M_d16 | 45.3 MB | 131 |
| M_d16+inv | 47.7 MB | 138 |

## Training (per run)

| variant | bytes | note |
|---|---|---|
| B0 | 57.9 MB | raw training normal (402371 s x 36 tags) sent once |
| B1 / B2 | 0 | zones train locally |
| M | 1.3 GB | split learning, epochs [19, 25, 25, 25, 25], upper bound |
| M_d16 | 1.9 GB | split learning, epochs [25, 25, 25, 25, 15], upper bound |

## Horizontal FL (per run, all 5 zones, all clients)

| key | bytes (mean) | rounds (mean over zones) | runs |
|---|---|---|---|
| fed-16 | 32.0 MB | 23.9 | 10 |
| fed-4 | 32.0 MB | 23.9 | 10 |
| fed-full | 30.6 MB | 22.9 | 5 |
| fedC1-16 | 116.0 MB | 87.0 | 5 |
| fedC1-4 | 101.8 MB | 76.2 | 5 |
| fedC2-16 | 86.5 MB | 65.2 | 5 |
| fedC2-4 | 92.0 MB | 68.6 | 5 |
| fedC3-16 | 93.3 MB | 70.2 | 5 |
| fedC3-4 | 75.1 MB | 56.4 | 5 |
| fedC4-16 | 118.9 MB | 88.9 | 5 |
| fedC4-4 | 118.8 MB | 89.0 | 5 |
| fedC5-16 | 117.1 MB | 88.0 | 5 |
| fedC5-4 | 129.8 MB | 97.2 | 5 |
| fedper-16 | 30.0 MB | 22.9 | 5 |
| fedper-4 | 32.3 MB | 24.7 | 5 |
| fedper-full | 30.8 MB | 23.6 | 5 |
| fedperC4-16 | 110.4 MB | 85.0 | 5 |
| fedperC4-4 | 117.7 MB | 90.3 | 5 |

Zone model parameters (hidden 32, latent 8): Z1 10636 (46.6 kB serialized), Z2 10958 (47.9 kB serialized), Z3 11441 (49.8 kB serialized), Z4 10636 (46.6 kB serialized), Z56 12085 (52.4 kB serialized)
