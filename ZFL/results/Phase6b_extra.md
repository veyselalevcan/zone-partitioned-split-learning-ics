# Phase 6b: A12 (Mar 2026) and CISS 2019, local vs FedAvg

Protocol: DESIGN.md D11, "Phase 6b protocol" (fixed before any 6b result). Labels:
`scripts/13_extra_labels.py` → `labels/extra_attacks.csv`. Evaluation: `scripts/14_extra_eval.py`,
seeds 42–44, outputs `results/extra_eval_seed{42,43,44}.json`. Default threshold only (D11). The
protocol makes this part descriptive because n is small.

## 1. Data available

| Campaign | Windows | Visible | Normal rows (fit + test) | Test normal |
|---|---|---|---|---|
| A12 | 11 | 7 | 2.5 h | last 15 % = 0.38 h (one block) |
| CISS fold 1 (fit 27+28 Aug, test 29+30) | 10 in test | 4 | 7.4 h in total | 6.46 h |
| CISS fold 2 (fit 29+30 Aug, test 27+28) | 10 in test | 7 | | 0.99 h |

Training windows (stride as in Phases 2–6): A12 6 502, CISS f1 3 020, CISS f2 19 765.
Invariants enabled after fitting on the site's normal data (out of 9): A12 8, CISS f1 5, CISS f2 6.
A disabled invariant is one whose actuator never runs in that site's normal rows.

## 2. Results (all 18 runs)

Detection of visible attacks is complete in every run and both variants: A12 7/7, CISS f1 4/4,
CISS f2 7/7. Every attack flagged not visible is detected as well. The K1 zone models alone detect
all of them.

The pre-registered false-alarm measure (FA/h = alarm onsets per hour of test normal) is
misleading here. Several runs alarm **almost continuously** on test normal, which gives few onsets
but no usable detector. The table therefore also shows the share of test-normal seconds in alarm
(window FPR).

| Run | Seed | FA/h local | FA/h fed | Alarm-on share local | Alarm-on share fed |
|---|---|---|---|---|---|
| A12 | 42 | 2.67 | 2.67 | 0.509 | 0.056 |
| A12 | 43 | 5.33 | 5.33 | 0.073 | 0.044 |
| A12 | 44 | 8.00 | 10.67 | 0.082 | 0.065 |
| CISS f1 | 42 | 0.46 | 2.01 | 0.993 | 0.065 |
| CISS f1 | 43 | 0.15 | 0.31 | 1.000 | 0.999 |
| CISS f1 | 44 | 0.15 | 0.46 | 1.000 | 0.999 |
| CISS f2 | 42–44 | 1.01 | 1.01 | 1.000 | 1.000 |

In CISS f2 the invariants alone fire on 100 % of test normal (10/10 attacks "detected" by
invariants). Their ranges were fitted on 29+30 Aug and do not hold on 27+28 Aug.

## 3. Reading

1. **CISS 2019 does not discriminate.** In 8 of 12 CISS runs, and in all f2 runs, the detector is
   in alarm for ≥ 99 % of test normal. Models and invariants fitted on two days do not carry over
   to the other two days of the same campaign. This is the same day-to-day drift found in the G4
   check (R10_G4_check.md: same-site flag rate 16–57 %). The 100 % detection is therefore a
   consequence of permanent alarm, not evidence of detection skill.
2. **A12 is the only usable case, and it is weak.** Both variants detect 7/7 visible attacks. Fed
   has the lower alarm-on share in 3/3 seeds (0.056 vs 0.509, 0.044 vs 0.073, 0.065 vs 0.082), with
   equal or higher FA/h. All of this rests on one 0.38 h block of test normal (≈ 1 370 s, 1–4
   onsets), so no test is run. It is consistent with RQ6 (no measurable FedAvg gain) and gives a
   hint at most.
3. **FedAvg once pulls a drifting site out of permanent alarm** (CISS f1, seed 42: 0.993 → 0.065)
   but not in seeds 43/44. This is seed-dependent and is not claimed.
4. **Overall for RQ6:** the extra campaigns neither support nor contradict the Phase 6 result. On
   SWaT data after 2019, short normal periods plus day-to-day drift dominate both variants, and the
   default threshold calibrated on a few hours of normal does not hold for the next day.

## 4. Label and data limits (to state in the thesis)

- CISS 2019 has no per-row labels. Windows come from the AL/AR log (successful process-tag entries;
  end = AR or +5 min). Effects outside a window, or longer than 5 min, count as normal or are cut
  by the 30-min guard.
- Normal periods are short (A12 2.5 h, CISS 7.4 h) and lie between attacks. "Normal" may contain
  after-effects that the 30-min guard does not remove.
- The visible flag uses ranges from these short normal periods. For some windows the impact
  appears in non-target zones, and the flag conflicts with the inventory spot check (A12 #7,
  LIT101). Visible/not-visible is therefore uncertain, but this does not change the result
  because every window is detected anyway.
- A12 false alarms are measured on 0.38 h only. The FA/h values (2.7–10.7) carry about one onset
  per 0.38 h each and are not comparable with the 0.5–2 FA/h operating points of RQ1–RQ6.
- The alarm-on share was not in the pre-registered protocol; it is added after the runs because the
  onset count fails when the alarm never switches off. FA/h is reported as fixed.
