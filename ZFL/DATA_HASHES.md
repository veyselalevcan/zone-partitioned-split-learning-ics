# Input data checksums (SHA-256)

The data are not redistributed (SWaT: iTrust licence; HAI: obtain from the official release). These hashes
let a reader check that their copy matches the files used for every result in this repository.

| file | bytes | SHA-256 | note |
|---|---|---|---|
| SWaT_Dataset_Normal_v1.csv | 148530916 | d76e165a5a941ce8e93542d62d9dd50d2178302bc9607df4a793e93d97b680d4 | SWaT A1 (2015), normal week |
| SWaT_Dataset_Attack_v0.csv | 133005836 | e65f8b5c94ddeeda16f74ff3a1240caff3b7aafe655cac06da83b8fbf83ae671 | SWaT A1 (2015), attack period, CSV export of the official xlsx |
| train1.csv | 130293220 | f5ee576aabaa1f146e671a4228129e26ea921addd577a179c7e0299aefbc7c22 | HAI 20.07 |
| train2.csv | 101031373 | ec92d783e1f5bafa84cd0940c8acb6c5402b9bee6de7fe7539a8e4d06977a442 | HAI 20.07 |
| test1.csv | 121840298 | 32eea046dd7c72027c636948884afc084e82e246b950009208a7ea21971997f4 | HAI 20.07 |
| test2.csv | 64007804 | 0b21b05b0ebce16ee560c7d35aaf5ecba494d0801ebcbe93f0648e622bdc8a09 | HAI 20.07 |

The SWaT attack file is a CSV export of the official `SWaT_Dataset_Attack_v0.xlsx`; a fresh export may differ in
bytes (number formatting) without differing in values. Computed 2026-11-18.
