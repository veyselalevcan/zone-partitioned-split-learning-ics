# WADI vertical case study (Phase 7+, 2026-11-03)

Protocol: DESIGN.md "WADI case study protocol", fixed on 2026-11-03 before any WADI detector existed.
Code: `zfl/wadi.py`, `scripts/15_wadi_labels.py`, `16_wadi_vertical.py`, `17_wadi_stats.py`; post-hoc analysis
`18_wadi_monotone.py`. Raw results: `results/wadi_seed{42,43,44}.json`, `wadi_summary.md`, `wadi_monotone.md`.
Runs were on the local CPU with training stride 10. M stopped early after 12, 14 and 14 epochs.

## Setup in short
- WADI A1 (iTrust 2019 release): 85 tags in 3 zones. W1 = stage 1 (12 tags), W2 = stage 2/2A/2B (66), W3 = stage 3 (7).
- Test set: 14 attacks (the label segments) and 42.1 h of test normal.
- Labels from the measured-impact rule:
  - 8 of 14 attacks have visible impact (#1, 2, 3, 4, 6, 10, 11, 14).
  - Only 2 are cross-zone: #6 and #10, both W1 + W2.
  - Localisation is scored against these impact zones because there is no target list on disk.
- No invariants, so B2, M+inv and the GRAD-RL chain are not run.

## Result under the fixed protocol (`wadi_summary.md`)
Detections are out of 14 attacks, mean over seeds.

| | B0 | B1 | B1-mean | M | M-mean |
|---|---|---|---|---|---|
| 1 FA/h | 13.0 | 5.7 | 5.3 | 8.0 | 13.7 |
| default FA/h | 4.04 | 2.24 | 0.69 | 4.31 | 3.19 |
| zone acc. (default) | 1.00 | 0.86 | 0.75 | 0.63 | 0.58 |

H1 (reframed), reported descriptively (14 attacks, low power):
- **M − B1 ≥ +3 at 1 FA/h with p < 0.05: not met.**
  - Max aggregation: +2.3, McNemar p = 0.092.
  - With tag-mean, M-mean − B1-mean = +8.3 (p < 0.001), but see the next section.
- **M ≥ B0 − 1 at 1 FA/h: not met for M** (8.0 vs 13.0, 15/0, p < 0.001). Met for M-mean (13.7).
- **Localisation M − B1 > 0: not met.** M is lower than B1 (0.63 vs 0.86) and M-mean is lower than B1-mean (0.58 vs 0.75).
- **H1-cross:** #6 and #10 are detected by every variant in every seed, so the two cross-zone attacks do not separate the variants.

## Caveat that changes the reading: alarm merging at low thresholds
On every curve, FA/h falls again below a multiplier of about 0.6–1.2 of the default threshold, even though the threshold keeps falling.

Seed 42 example for B0: m = 1.0 gives 4.25 FA/h with 10 attacks detected; m = 0.5 gives 0.88 FA/h with 13 detected.

The reason is that the alarms merge into a near-permanent alarm. FA/h counts onsets, so it drops, and attacks count as detected because the alarm is on almost everywhere. This is the same effect as in Phase 6b (CISS).

The protocol rule ("most detections with FA/h ≤ target") picks these points:
- at 1 and 2 FA/h for B0 and M-mean,
- at 2 FA/h for all variants.

The 13–14 detections in the table above are therefore mostly this artefact, not real detection. The window FPR at these points was not saved. It would need the scores again.

**Post-hoc sensitivity** (`wadi_monotone.md`, added after the results): operating points restricted to multipliers at or above the FA/h peak of each curve.

| | B0 | B1 | B1-mean | M | M-mean |
|---|---|---|---|---|---|
| 0.5 FA/h | 1.0 | 4.3 | 4.3 | 5.0 | 4.0 |
| 1 FA/h | 1.3 | 5.7 | 5.3 | 5.0 | 4.7 |
| 2 FA/h | 4.3 | 7.3 | 6.3 | 6.0 | 5.3 |
| visible attacks of 8 at 1 FA/h (per seed) | 2/0/1 | 5/4/4 | 4/4/4 | 3/4/3 | 4/3/3 |

On this branch the comparison changes:
- **M vs B1: no difference.** At 1 FA/h: −0.7 (5/3, p = 0.73). At 2 FA/h: −1.3 (6/2, p = 0.29).
- **M-mean vs B1-mean: no difference** (p ≥ 0.45).
- **The zone models beat central B0 at 0.5 and 1 FA/h.**
  - M − B0 at 1 FA/h: +3.7 (3/14, p = 0.013).
  - M-mean − B0 at 1 FA/h: +3.3 (2/12, p = 0.013).
  - At 2 FA/h the differences are no longer significant (p ≥ 0.23).
- **Cross-zone #6 and #10:** all zone variants detect both in 3/3 seeds. B0 detects them in 0/3 and 1/3 seeds.

## Answer
1. **The split-learning fusion M gives no detection gain over independent zone detectors B1 on WADI.** This holds under both readings, and H1 is not met.
2. **Localisation is worse with fusion**, as on SWaT.
3. **Whether zone models beat a central K1 depends on how the operating point is chosen.**
   - Under the fixed rule B0 looks best, but its 13 detections come from alarm merging.
   - On the monotone branch, all zone variants beat B0 at ≤ 1 FA/h.
   - Because this second reading is post-hoc, the B0 result counts as a hint, not a finding.

## Limits
1. Only 14 attacks. 6 have no measured impact, and only 2 are cross-zone, so power is low.
2. The time base is reconstructed (first date + Row s). Attack times are offset by −18 h from the official list, which shifts no label.
3. There is no target list, so localisation is scored against measured impact zones.
4. No invariants, no chain, no maintenance (no WADI knowledge base).
5. Training stride is 10 (SWaT used 5).
6. The monotone-branch rule and the visible-attack count were added after the results. The alarm-on share was not stored.
