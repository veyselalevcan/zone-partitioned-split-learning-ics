# G2 assessment: B0 / B1 / B2 on SWaT 2015 (2026-10-30)

Runs: seeds 42, 43, 44, full epochs (B0 25 epochs + maintenance). Tables: `baselines_summary.md`.
FA diagnostic: `b1_diagnostics_seed42.json` (`scripts/03_b1_diagnostics.py`, nothing tuned).

## 1. Results

Detected attacks (K1 + invariants), mean over 3 seeds:

| point | subset (n) | B0 | B1 | B2 |
|---|---|---|---|---|
| default threshold | all (36) | 30.3 | 32.0 | 33.0 |
| | cross-zone, either (17) | 17.0 | 17.0 | 17.0 |
| | intra-zone (19) | 13.3 | 15.0 | 16.0 |
| 2 FA/h | all (36) | 30.3 | 29.0 | 31.3 |
| | cross-zone, either (17) | 17.0 | 16.3 | 16.7 |
| 1 FA/h | all (36) | 29.7 | 7.7 (23 / 0 / 0) | 9.3 |
| | cross-zone, either (17) | 17.0 | 5.0 | 5.3 |
| 0.5 FA/h | all (36) | 29.0 | 0 | 0 |

Operating statistics at the default threshold: FA/h B0 1.76, B1 3.42, B2 3.45; window FPR on
attack-period normal B0 0.025, B1 0.46; zone localisation B0 0.80, B1 0.61 (paired difference
−0.20, 95 % CI [−0.31, −0.09]); median MTTD B0 30 s, B1 24 s.

## 2. What the numbers mean

1. **No cross-zone blindness.** At every point that B1 can reach (default, 2 FA/h), B1 detects all or
   all but one of the 17 cross-zone attacks (documented 11/11, measured 10.7/11). B1 loses no cross-zone
   attack that B0 detects at the default threshold. The cross-zone attacks of SWaT 2015 leave a
   strong local trace in at least one zone.
2. **The losses at 0.5 / 1 FA/h are false-alarm losses, not cross-zone losses.** B1 never gets below
   about 1 FA/h inside the multiplier range (0.5–8), so the 0.5 FA/h point is empty and the 1 FA/h point
   is reached in seed 42 only. Intra-zone attacks are lost in the same proportion as cross-zone ones.
3. **Cause: drift in a small zone model.** Diagnostic, seed 42, attack-period normal:

   | detector | windows above threshold | FA/h (K1 only) |
   |---|---|---|
   | B0 | 3.2 % | 2.1 |
   | Z1 | 1.3 % | 0.5 |
   | Z2 | 8.8 % | 1.6 |
   | Z3 | 0.2 % | 0.7 |
   | Z4 | 48.4 % | 2.5 |
   | Z56 | 1.2 % | 1.1 |

   Z4 = {AIT401, AIT402, FIT401, LIT401}. Its share of windows above threshold grows from 5 % on 28 Dec
   to 42 % on 30 Dec and 100 % on 2 Jan; Z2 (AIT202/203) grows from 1 Jan. In the central model the
   same analyser drift is diluted across 36 inputs; in a 4-tag model it dominates the score. This is the
   analyser drift that already led to label rule revision 1 (AIT excluded from the impact label).
   The maintenance window (30 Dec 02:10–08:10) is before most of this drift.
4. B2 vs B1: the cross-zone invariants add about one intra-zone attack (#16) and nothing on the
   cross-zone set, because B1 already detects those.

## 3. Gate rule (DESIGN §5.5)

- Rule: "if B1 ≈ B0 (difference ≤ 1 attack on cross-zone attacks at every FA/h point), the vertical
  hypothesis is weak → discuss pivot before building M".
- Literally, the rule is **not** met: at 0.5 and 1 FA/h B1 is 11–17 attacks behind.
- But the mechanism H1 is about (zone models cannot see cross-zone attacks) is **not observed**. At
  the points where B1 is not false-alarm limited, the difference is ≤ 1. The gap at low FA/h comes from
  the analyser drift of point 3.
- H1 success criterion ("B1 misses ≥ 2 cross-zone attacks that B0 detects") is met only at the
  false-alarm-limited points, so it would be the wrong reason to claim H1.

**Assessment: the vertical hypothesis in its cross-zone form is weak on SWaT 2015 → pivot
discussion.** What the zone split does cost is (a) robustness to single-sensor drift at low FA/h
and (b) zone localisation (−0.20).

## 4. Options for the G2 decision

| | Option | Effect on the plan |
|---|---|---|
| A | Reframe H1: "M recovers the low-FA detection and the localisation of B0 that zone-local models lose, without sharing raw data". Cross-zone attacks become a case analysis (2015 + A12 #7 + CISS 2019 multi-stage). | M, M+inv, M-frozen still built (weeks 3–4). Main comparison: M vs B1 and M vs B0 at 0.5 / 1 FA/h and localisation. |
| B | Post-hoc sensitivity run first: B0/B1/B2 with analyser tags excluded from K1 (or per-zone drift maintenance). | ≈ 4 h CPU. The choice is informed by attack-period normal data, so it is reported as a sensitivity analysis, never as the main result. |
| C | Drop the vertical level, move to the horizontal level (cross-plant, G4). | Phases 3–5 shrink; RQ1–RQ3 answered negatively with these results. |

Independent of the choice: extend the multiplier range (e.g. up to 32) for B1/B2 so that 1 FA/h and
0.5 FA/h are reachable points instead of empty ones. This is evaluation only, it changes no model.

## 5. Addendum after the G2 decision: extended operating curve (2026-10-30)

Re-evaluation of the same models (no retraining) with multipliers 0.5–32 (DESIGN 5.5, change 1) and the
tag-mean aggregation (change 2). Mean over seeds 42–44, all from `baselines_summary.md`:

| point | subset (n) | B0 | B1 | B2 | B1-mean | B2-mean |
|---|---|---|---|---|---|---|
| 0.5 FA/h | all (36) | 29.0 | 18.3 | 25.7 | 19.7 | 27.0 |
| | cross-zone either (17) | 17.0 | 14.0 | 15.0 | 14.7 | 15.7 |
| | intra-zone (19) | 12.0 | 4.3 | 10.7 | 5.0 | 11.3 |
| 1 FA/h | all (36) | 29.7 | 20.0 | 26.7 | 21.7 | 27.7 |
| | cross-zone either (17) | 17.0 | 14.3 | 15.3 | 15.0 | 16.0 |
| | cross-zone documented (11) | 11.0 | 9.3 | 10.3 | 10.0 | 11.0 |
| | intra-zone (19) | 12.7 | 5.7 | 11.3 | 6.7 | 11.7 |

Correction to §1–§3: the 1 FA/h values 7.7 (B1) and 0 (0.5 FA/h) were empty curve points (B1 never
reached the target within 0.5–8), not measured detection. With the extended curve B1 loses about 3 of
the 17 cross-zone attacks at 0.5 / 1 FA/h (pooled McNemar 9/0, p = 0.004 at 0.5 FA/h; 8/0, p = 0.008 at
1 FA/h), so the literal H1 criterion ("B1 misses ≥ 2 cross-zone attacks that B0 detects") is met at the
low-FA points. It loses about 7–8 of the 19 intra-zone attacks at the same points, i.e. relatively more
(≈ 40 % vs ≈ 17 %). The conclusion of §3 therefore stands in a weaker form: the zone split costs
detection at low FA/h mainly through drift false alarms, on intra- and cross-zone attacks alike, and
does not show a specific cross-zone blindness. The reframed H1 (DESIGN 5.5) is unaffected. The
explicit cross-zone invariants (B2) recover most of the loss: 26.7 at 1 FA/h, still 3 below B0
(10/1, p = 0.012). Tag-mean aggregation helps B1 only slightly (21.7) and lowers its default-threshold
FA/h from 3.4 to 2.6.
