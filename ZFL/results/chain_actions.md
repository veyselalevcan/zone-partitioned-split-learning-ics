# Chain actions by type (DESIGN 13.2)

B0 v2.1 decisions: `live`; Split-Fusion+Inv (M+inv) at m*, seeds 42-46, v2.1 policy.
Normal operation as in GRAD-RL 07_live_analysis.py. Disruptive = BLOCK_SOURCE, EMERGENCY_SHUTDOWN, ISOLATE_PLC_NETWORK, RESTORE_PLC_STATE.

## Per day of normal operation

| action | mode | B0 | M+inv mean | M+inv min-max |
|---|---|---|---|---|
| ALERT_OPERATOR | AUTONOMOUS | 17.8 | 34.5 | 22.0-47.5 |
| ALERT_OPERATOR | HUMAN_APPROVAL | 0.7 | 2.2 | 2.0-2.5 |
| BLOCK_SOURCE * | AUTONOMOUS | 41.3 | 40.8 | 26.2-57.7 |
| BLOCK_SOURCE * | HUMAN_APPROVAL | 1.0 | 2.3 | 2.0-2.5 |
| EMERGENCY_SHUTDOWN * | HUMAN_APPROVAL | 1.0 | 1.3 | 0.0-2.2 |
| RESTORE_PLC_STATE * | AUTONOMOUS | 37.6 | 37.3 | 24.3-58.9 |
| RESTORE_PLC_STATE * | HUMAN_APPROVAL | 1.0 | 2.3 | 2.0-2.5 |
| VERIFY_SENSORS | AUTONOMOUS | 8.7 | 18.4 | 11.4-26.7 |

False incidents / day: B0 51.2, M+inv 43.1 (38.6-47.0). Disruptive / day: B0 81.9, M+inv 84.0 (56.7-123.2). (* = disruptive)

## Inside attack windows (+300 s), total over the 36 attacks

| action | mode | B0 | M+inv mean |
|---|---|---|---|
| ALERT_OPERATOR | AUTONOMOUS | 116 | 138.0 |
| ALERT_OPERATOR | HUMAN_APPROVAL | 251 | 245.2 |
| BLOCK_SOURCE * | AUTONOMOUS | 137 | 154.4 |
| BLOCK_SOURCE * | HUMAN_APPROVAL | 254 | 248.4 |
| EMERGENCY_SHUTDOWN * | HUMAN_APPROVAL | 242 | 243.8 |
| RESTORE_PLC_STATE * | AUTONOMOUS | 145 | 155.6 |
| RESTORE_PLC_STATE * | HUMAN_APPROVAL | 253 | 247.0 |
| VERIFY_SENSORS | AUTONOMOUS | 20 | 16.2 |
