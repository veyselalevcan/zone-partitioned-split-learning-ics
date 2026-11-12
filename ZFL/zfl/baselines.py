"""B0 (central K1), B1 (zone-local K1s) and B2 (B1 + cross-zone invariants) for SWaT 2015.

Training follows GRAD-RL scripts/01_train_detectors.py (K1 part): normal-only training with
validation early stopping, calibration on validation normal, maintenance on the 30 Dec
new-regime window. Evaluation follows FL-WGANGP flwgan/evaluate.py (eval_2015): 36 attacks,
false alarms on attack-period normal data, operating curve over threshold multipliers.

A detector here is a list of (zone, K1Detector) pairs. B0 has one pair covering all features;
B1 has one per zone. The plant ratio of a window is max over pairs of score / threshold.
"""

from __future__ import annotations

import numpy as np

from gradrl.data import Dataset
from gradrl.k1_detector import K1Detector, persistent_alarms

CURVE = np.geomspace(0.5, 32.0, 25)     # threshold multipliers; FL-WGANGP used 0.5-8 (17), extended at G2
TARGETS = (0.5, 1.0, 2.0)               # false alarms per hour


def k1_inputs(ds: Dataset, exclude: set[str]) -> list[int]:
    """Feature indices K1 can model: not constant in normal training data, not excluded."""
    trn = ds.X[ds.end[ds.mask("train", normal=True)]]
    return [i for i, (f, sd) in enumerate(zip(ds.features, trn.std(0))) if sd > 0 and f not in exclude]


def train_k1(ds: Dataset, idx: list[int], k1cfg: dict, stride: int, maintain: bool = True,
             verbose: bool = False, det_cls: type = K1Detector) -> tuple[K1Detector, K1Detector]:
    """Return (base, maintained) detectors for the feature subset `idx`.

    det_cls: detector class (default GRAD-RL K1; zfl.transformer.K1DetectorT for DESIGN 14)."""
    tr = ds.windows(np.flatnonzero(ds.mask("train", normal=True))[::stride])
    va = ds.windows(np.flatnonzero(ds.mask("val", normal=True))[::stride])
    k1 = det_cls(len(ds.features), dict(k1cfg), idx).fit(tr, va, verbose=verbose)
    val_all = np.flatnonzero(ds.mask("val", normal=True))
    k1.calibrate(ds.windows(val_all))
    base = det_cls(len(ds.features), dict(k1cfg), idx)
    base.model.load_state_dict({k: v.clone() for k, v in k1.model.state_dict().items()})
    base.mu, base.threshold, base.history = k1.mu.copy(), k1.threshold, {k: list(v) for k, v in k1.history.items()}
    rc = np.flatnonzero(ds.mask("recal", normal=True))
    if maintain and len(rc):
        mix = np.concatenate([np.flatnonzero(ds.mask("train", normal=True))[::stride * 4], rc[::max(1, stride // 2)]])
        k1.cfg = {**k1.cfg, "epochs": k1cfg["recal_epochs"]}
        k1.fit(ds.windows(mix), ds.windows(np.concatenate([val_all[::stride], rc[::stride]])), verbose=verbose)
        k1.calibrate(ds.windows(np.concatenate([val_all, rc])))
    return base, k1


def zone_ratios(ds: Dataset, dets: list[tuple[str, K1Detector]], chunk: int = 20000) -> tuple[np.ndarray, np.ndarray]:
    """Per-window ratio for each detector (n, D) and the top culprit feature of the plant (n,)."""
    n = len(ds.end)
    R = np.zeros((n, len(dets)), np.float32)
    top = np.zeros(n, np.int16)
    best = np.full(n, -np.inf, np.float32)
    for i in range(0, n, chunk):
        w = ds.windows(np.arange(i, min(n, i + chunk)))
        for j, (_, k1) in enumerate(dets):
            s, c = k1.score(w)
            r = s / k1.threshold
            R[i:i + len(r), j] = r
            upd = r > best[i:i + len(r)]
            top[i:i + len(r)][upd] = c[upd].argmax(1)
            best[i:i + len(r)] = np.maximum(best[i:i + len(r)], r)
    return R, top


def tag_mean_ratio(ds: Dataset, R: np.ndarray, dets: list[tuple[str, K1Detector]], q: float, margin: float) -> np.ndarray:
    """Plant ratio from the mean of per-tag normalised errors over all modelled tags (central K1 formula).

    A zone score is the mean of its tags' normalised errors, so the plant mean is the tag-count-weighted
    mean of the zone scores; it is calibrated on validation + recalibration normal (G2, DESIGN 5.5).
    """
    n = np.array([len(k1.idx) for _, k1 in dets], np.float64)
    thr = np.array([k1.threshold for _, k1 in dets], np.float64)
    raw = (R * thr * n).sum(1) / n.sum()
    cal = ds.mask("val", normal=True) | ds.mask("recal", normal=True)
    return (raw / (np.quantile(raw[cal], q) * margin)).astype(np.float32)[:, None]


def _onsets(a: np.ndarray) -> int:
    return int(np.sum(np.diff(np.r_[0, a.astype(int)]) == 1))


def evaluate(ds: Dataset, R: np.ndarray, top: np.ndarray, det_zone: list[str], inv_flags: np.ndarray,
             zone_of_feature: dict[str, str], asset_of_feature: dict[str, str], attacks: list[dict],
             persistence: dict, zone_R: np.ndarray | None = None) -> dict:
    """Detection, false alarms, MTTD, localisation and the operating curve with per-attack flags.

    The plant ratio is R.max(1). `zone_R` (one column per name in `det_zone`) gives the window zone
    when the plant ratio is an aggregate (tag-mean); by default the columns of R are used.
    """
    k, n = persistence["k"], persistence["n"]
    ratio = R.max(1)
    inv_any = inv_flags.any(1) if inv_flags.shape[1] else np.zeros(len(ratio), bool)
    nt = ds.mask("test", normal=True)
    hours = nt.sum() / 3600
    att_ids = [a["id"] for a in attacks if (ds.attack == a["id"]).any()]
    tz = {a["id"]: {zone_of_feature[p] for p in a["points"] if p in zone_of_feature} for a in attacks}
    ta = {a["id"]: {asset_of_feature[p] for p in a["points"] if p in asset_of_feature} for a in attacks}
    # window zone: detector with the largest ratio (B1/B2) or zone of the top culprit feature (B0)
    feats = np.array(ds.features)
    if len(det_zone) > 1:
        wzone = np.array(det_zone)[(R if zone_R is None else zone_R).argmax(1)]
    else:
        wzone = np.array([zone_of_feature.get(f, "?") for f in feats])[top]
    wasset = np.array([asset_of_feature.get(f, "?") for f in feats])[top]

    def run(m: float) -> tuple[np.ndarray, np.ndarray]:
        ka = persistent_alarms(ratio > m, ds.episode, k, n)
        return ka, ka | inv_any

    k1_alarm, alarm = run(1.0)
    per = []
    for aid in att_ids:
        idx = np.flatnonzero(ds.attack == aid)
        al = idx[k1_alarm[idx]]
        first = np.flatnonzero(alarm[idx])

        def majority(lab):
            v, c = np.unique(lab[al], return_counts=True)
            return v[c.argmax()]
        per.append({"attack": aid, "split": str(ds.split[idx[0]]),
                    "k1_detected": bool(k1_alarm[idx].any()), "detected": bool(len(first)),
                    "inv_detected": bool(inv_any[idx].any()),
                    "mttd_s": float(first[0] + ds.T - 1) if len(first) else None,
                    "k1_window_recall": float(k1_alarm[idx].mean()), "max_ratio": float(ratio[idx].max()),
                    "zone_correct": bool(majority(wzone) in tz[aid]) if len(al) and tz[aid] else None,
                    "asset_correct": bool(majority(wasset) in ta[aid]) if len(al) and ta[aid] else None})
    curve = []
    for m in CURVE:
        ka, fa = run(float(m))
        curve.append({"m": float(m),
                      "k1_detected_ids": [a for a in att_ids if ka[ds.attack == a].any()],
                      "detected_ids": [a for a in att_ids if fa[ds.attack == a].any()],
                      "k1_fa_per_hour": _onsets(ka[nt]) / hours, "fa_per_hour": _onsets(fa[nt]) / hours,
                      "on_share": float(fa[nt].mean())})                 # Phase 8.2
    det = [p for p in per if p["detected"]]
    out = {
        "attacks": len(per),
        "k1_detected": int(sum(p["k1_detected"] for p in per)),
        "detected": len(det),
        "fa_per_hour": _onsets(alarm[nt]) / hours,
        "k1_fa_per_hour": _onsets(k1_alarm[nt]) / hours,
        "window_fpr": float(alarm[nt].mean()),
        "median_mttd_s": float(np.median([p["mttd_s"] for p in det])) if det else None,
        "zone_accuracy": _mean([p["zone_correct"] for p in per]),
        "asset_accuracy": _mean([p["asset_correct"] for p in per]),
        "normal_test_hours": round(float(hours), 2),
        "per_attack": per,
        "curve": curve,
    }
    for t in TARGETS:
        out[f"at_{t}"] = at_fa(curve, t)
        out[f"mono_{t}"] = at_fa(curve, t, mono=True)                    # Phase 8.2 secondary rule
    return out


def at_fa(curve: list[dict], target: float, mono: bool = False) -> dict:
    """Most sensitive curve point with fa_per_hour <= target (K1 + invariants), and the K1-only one.

    mono (DESIGN 8.2): only multipliers at or above the FA/h peak, where alarms have not merged."""
    def branch(key):
        if not mono:
            return curve
        peak = max(range(len(curve)), key=lambda i: curve[i][key])
        return curve[peak:]
    ok = [c for c in branch("fa_per_hour") if c["fa_per_hour"] <= target]
    ok_k1 = [c for c in branch("k1_fa_per_hour") if c["k1_fa_per_hour"] <= target]
    c = min(ok, key=lambda c: c["m"]) if ok else None
    c1 = min(ok_k1, key=lambda c: c["m"]) if ok_k1 else None
    return {"m": c["m"] if c else None, "detected_ids": c["detected_ids"] if c else [],
            "detected": len(c["detected_ids"]) if c else 0, "fa_per_hour": c["fa_per_hour"] if c else None,
            "on_share": c.get("on_share") if c else None,
            "k1_m": c1["m"] if c1 else None, "k1_detected": len(c1["k1_detected_ids"]) if c1 else 0,
            "k1_detected_ids": c1["k1_detected_ids"] if c1 else []}


def _mean(v: list) -> float | None:
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else None
