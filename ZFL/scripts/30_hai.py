"""HAI 20.07 second-plant check: H-B0 / H-B1 / H-M / H-Mfrozen for one seed (DESIGN.md 15.A).

  H-B0       central K1 over all 51 tags (GRAD-RL v2 K1 settings)
  H-B1       zone LSTM-AEs ZB / ZT / ZW / ZH (zone_k1), plant ratio = max over zones; also tag-mean (-mean)
  H-M        vertical model (zone AEs + fusion F, split learning, D3); max and tag-mean
  H-Mfrozen  F trained on the frozen H-B1 zone AEs of the same seed (no gradients to the zones)
No invariants, no recalibration window. Zone localisation is scored against the target processes
(attack_P1..P3, 15.A3). Training stride 5 (15.A4; stride 10 only if a run exceeds the RAM, then reported).

Models: ZFL/artifacts/HAI<tag>/<B0|B1|M|M-frozen>/seed<s>/; results: ZFL/results/hai<tag>_seed<s>.json

Usage:  python scripts/30_hai.py --seed 42 [--stride 5] [--eval-only]
        python scripts/30_hai.py --seed 42 --smoke     (1 epoch, timing only, no attack evaluation)
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config  # noqa: E402

from zfl import hai  # noqa: E402
from gradrl.k1_detector import K1Detector  # noqa: E402
from zfl.baselines import evaluate, k1_inputs, tag_mean_ratio, train_k1, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, train_vertical, vertical_scores  # noqa: E402


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def main(seed: int, stride: int, eval_only: bool, smoke: bool) -> None:
    t0 = time.time()
    tag = "_smoke" if smoke else ""
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    df, feats, targets = hai.load_frame()
    attacks = hai.attacks_of(df, targets, feats)
    ds = hai.build_dataset(cfg, df, feats)
    del df
    gc.collect()
    log(f"data: windows={len(ds.end)} features={len(ds.features)} attacks={len(attacks)} "
        f"train={int(ds.mask('train', normal=True).sum())} val={int(ds.mask('val', normal=True).sum())} "
        f"test-normal={int(ds.mask('test', normal=True).sum())}", t0)
    k1cfg = {**cfg["k1"], "seed": seed}
    if smoke:
        k1cfg["epochs"], k1cfg["recal_epochs"] = 1, 1
    zk1 = {**k1cfg, **zcfg["zone_k1"]}
    idx_all = k1_inputs(ds, set())
    zones = {}
    for i in idx_all:
        zones.setdefault(hai.zone_of(ds.features[i]), []).append(i)
    zones = {z: zones[z] for z in ("ZB", "ZT", "ZW", "ZH") if z in zones}
    names = list(zones)
    zone_of_f = {f: hai.zone_of(f) for f in ds.features}
    pers = cfg["k1"]["persistence"]
    noflags = np.zeros((len(ds.end), 0), bool)
    art = ZFL_ROOT / "artifacts" / f"HAI{tag}"
    out_path = ZFL_ROOT / "results" / f"hai{tag}_seed{seed}.json"
    res = {"seed": seed, "design": "15.A", "stride": stride, "epochs": k1cfg["epochs"],
           "zones": {z: [ds.features[i] for i in v] for z, v in zones.items()},
           "targets": {str(k): v for k, v in targets.items()}, "training": {}, "variants": {}}
    log("zones " + ", ".join(f"{z}={len(v)}" for z, v in zones.items()), t0)

    def save():
        out_path.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")

    def put(name, r):
        res["variants"][name] = r
        save()
        log(f"{name}: detected {r['detected']}/{r['attacks']}, FA/h {r['fa_per_hour']:.2f}, "
            f"@0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/{r['at_2.0']['detected']}, "
            f"zone acc {r['zone_accuracy']}", t0)

    def timed(key, fn):
        t = time.time()
        obj = fn()
        hist = obj.history["val"]
        res["training"][key] = {"seconds": time.time() - t, "epochs": len(hist)}
        log(f"train {key}: {time.time() - t:.0f}s, {len(hist)} epochs", t0)
        save()
        return obj

    # H-B0
    d0 = art / "B0" / f"seed{seed}" / "central"
    if eval_only:
        b0 = K1Detector.load(d0)
    else:
        b0 = timed("H-B0", lambda: train_k1(ds, idx_all, k1cfg, stride)[1])
        b0.save(d0)
    if not smoke:
        R, top = zone_ratios(ds, [("all", b0)])
        put("H-B0", evaluate(ds, R, top, ["all"], noflags, zone_of_f, {}, attacks, pers))

    # H-B1
    dets = []
    for z, idx in zones.items():
        dz = art / "B1" / f"seed{seed}" / z
        if eval_only:
            k1 = K1Detector.load(dz)
        else:
            k1 = timed(f"H-B1/{z}", lambda idx=idx: train_k1(ds, idx, zk1, stride)[1])
            k1.save(dz)
        dets.append((z, k1))
    if not smoke:
        R, top = zone_ratios(ds, dets)
        put("H-B1", evaluate(ds, R, top, names, noflags, zone_of_f, {}, attacks, pers))
        Rm = tag_mean_ratio(ds, R, dets, k1cfg["threshold_quantile"], k1cfg["threshold_margin"])
        put("H-B1-mean", evaluate(ds, Rm, top, names, noflags, zone_of_f, {}, attacks, pers, zone_R=R))

    # H-M and H-Mfrozen
    for model in ("M", "M-frozen"):
        dm = art / model / f"seed{seed}"
        if eval_only:
            v = VerticalDetector.load(dm)
        else:
            states = None
            if model == "M-frozen":
                states = [K1Detector.load(art / "B1" / f"seed{seed}" / z).model.state_dict() for z in names]
            v = timed(f"H-{model}", lambda states=states, model=model: train_vertical(
                ds, zones, zk1, stride, frozen=model == "M-frozen", zone_states=states))
            v.save(dm)
        if not smoke:
            R, Mr, top = vertical_scores(ds, v)
            code = "H-M" if model == "M" else "H-Mfrozen"
            put(code, evaluate(ds, R, top, names + names, noflags, zone_of_f, {}, attacks, pers))
            put(f"{code}-mean", evaluate(ds, Mr, top, names + names, noflags, zone_of_f, {}, attacks, pers, zone_R=R))
    save()
    log("done", t0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stride", type=int, default=5)
    ap.add_argument("--eval-only", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    main(a.seed, a.stride, a.eval_only, a.smoke)
