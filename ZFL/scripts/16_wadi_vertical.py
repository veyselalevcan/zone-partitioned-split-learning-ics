"""WADI vertical case study: B0 / B1 / M for one seed (DESIGN.md D11, WADI case study protocol).

  B0  central K1 over all 85 tags (GRAD-RL v2 K1 settings)
  B1  zone LSTM-AEs W1 / W2 / W3 (zone_k1), plant ratio = max over zones; also tag-mean (B1-mean)
  M   vertical model (zone AEs + fusion F, split learning as Phase 3); max and tag-mean (M-mean)
No invariants, no maintenance (no recalibration window). Localisation is scored against the measured
impact zones of labels/wadi_attacks.csv (no target list on disk).

Results: ZFL/results/wadi_seed<s>.json; models: ZFL/artifacts/WADI/<B0|B1|M>/seed<s>/

Usage:  python scripts/16_wadi_vertical.py --seed 42 [--epochs N] [--tag _smoke]
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config  # noqa: E402

from zfl import wadi  # noqa: E402
from gradrl.k1_detector import K1Detector  # noqa: E402
from zfl.baselines import evaluate, k1_inputs, tag_mean_ratio, train_k1, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, train_vertical, vertical_scores  # noqa: E402

STRIDE = 10


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def main(seed: int, epochs: int | None, tag: str, eval_only: bool = False) -> None:
    """eval_only (DESIGN 8.2): load the saved models and re-run the evaluation only."""
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    df, feats = wadi.load_frame()
    ds = wadi.build_dataset(cfg, df, feats)
    del df
    gc.collect()
    log(f"data: windows={len(ds.end)} features={len(ds.features)}", t0)
    k1cfg = {**cfg["k1"], "seed": seed}
    if epochs:
        k1cfg["epochs"], k1cfg["recal_epochs"] = epochs, max(1, epochs // 4)
    idx_all = k1_inputs(ds, set())
    zones = {}
    for i in idx_all:
        zones.setdefault(wadi.zone_of(ds.features[i]), []).append(i)
    zones = dict(sorted(zones.items()))
    names = list(zones)
    zone_of_f = {f: wadi.zone_of(f) for f in ds.features}
    lab = pd.read_csv(ZFL_ROOT.parent / "labels" / "wadi_attacks.csv")
    imp = {int(r.id): (r.impact_tags.split(";") if isinstance(r.impact_tags, str) else []) for r in lab.itertuples()}
    attacks = [{**a, "points": imp[a["id"]]} for a in wadi.attacks_of(ds.frame)]
    pers = cfg["k1"]["persistence"]
    noflags = np.zeros((len(ds.end), 0), bool)
    art = ZFL_ROOT / "artifacts" / f"WADI{tag}"
    out_path = ZFL_ROOT / "results" / f"wadi{tag}_seed{seed}.json"
    res = {"seed": seed, "stride": STRIDE, "zones": {z: [ds.features[i] for i in v] for z, v in zones.items()},
           "variants": {}}
    log("K1 inputs " + ", ".join(f"{z}={len(v)}" for z, v in zones.items()), t0)

    def put(name, r):
        res["variants"][name] = r
        out_path.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        log(f"{name}: detected {r['detected']}/{r['attacks']}, FA/h {r['fa_per_hour']:.2f}, window FPR "
            f"{r['window_fpr']:.4f}, @0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/"
            f"{r['at_2.0']['detected']}, zone acc {r['zone_accuracy']}", t0)

    if eval_only:
        b0 = K1Detector.load(art / "B0" / f"seed{seed}" / "central")
    else:
        _, b0 = train_k1(ds, idx_all, k1cfg, STRIDE)
        b0.save(art / "B0" / f"seed{seed}" / "central")
    R, top = zone_ratios(ds, [("all", b0)])
    put("B0", evaluate(ds, R, top, ["all"], noflags, zone_of_f, {}, attacks, pers))

    zk1 = {**k1cfg, **zcfg["zone_k1"]}
    dets = []
    for z, idx in zones.items():
        if eval_only:
            k1 = K1Detector.load(art / "B1" / f"seed{seed}" / z)
        else:
            _, k1 = train_k1(ds, idx, zk1, STRIDE)
            k1.save(art / "B1" / f"seed{seed}" / z)
        dets.append((z, k1))
    R, top = zone_ratios(ds, dets)
    put("B1", evaluate(ds, R, top, names, noflags, zone_of_f, {}, attacks, pers))
    Rm = tag_mean_ratio(ds, R, dets, k1cfg["threshold_quantile"], k1cfg["threshold_margin"])
    put("B1-mean", evaluate(ds, Rm, top, names, noflags, zone_of_f, {}, attacks, pers, zone_R=R))

    vcfg = {**zk1}
    if eval_only:
        v = VerticalDetector.load(art / "M" / f"seed{seed}")
    else:
        v = train_vertical(ds, zones, vcfg, STRIDE)
        v.save(art / "M" / f"seed{seed}")
    res["M_epochs"] = len(v.history["val"])
    R, Mr, top = vertical_scores(ds, v)
    put("M", evaluate(ds, R, top, names + names, noflags, zone_of_f, {}, attacks, pers))
    put("M-mean", evaluate(ds, Mr, top, names + names, noflags, zone_of_f, {}, attacks, pers, zone_R=R))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--tag", default="")
    ap.add_argument("--eval-only", action="store_true")
    a = ap.parse_args()
    main(a.seed, a.epochs, a.tag, a.eval_only)
