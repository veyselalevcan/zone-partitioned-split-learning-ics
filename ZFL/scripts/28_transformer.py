"""Encoder-family robustness check: Transformer AE variants for one seed (DESIGN.md 14).

  B0-T     central K1 with the Transformer AE (d_model 64, latent 16) + all 9 invariants
  B1-T     5 zone Transformer AEs (d_model 32, latent 8), max over zones, only intra-zone invariants
  B2-T     B1-T + the 5 cross-zone invariants (no new training)
  M-T      zone Transformer AEs + fusion F, split learning, masked-zone prediction (D3)
  M+inv-T  M-T + the 5 cross-zone invariants (no new training)
Every variant is also evaluated with the tag-mean aggregation (suffix -mean, DESIGN 5.5).
Training, thresholds and evaluation are those of 01_baselines.py / 04_vertical.py; only the model class differs.
Fallback (14.1): a model whose validation loss is NaN or never below its epoch-1 value is retrained once
with lr 0.0001; this is recorded in the result file.

Models: ZFL/artifacts/<B0-T|B1-T|M-T><tag>/seed<s>/; results: ZFL/results/transformer<tag>_seed<s>.json

Usage:  python scripts/28_transformer.py --seed 42 [--variants B,M] [--eval-only]
        python scripts/28_transformer.py --seed 42 --smoke     (1 epoch, timing only, no attack evaluation)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition, zone_of  # noqa: E402

from gradrl.data import build_dataset, load_swat_attacks  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k3_graph import Topology  # noqa: E402

from zfl.baselines import evaluate, k1_inputs, tag_mean_ratio, train_k1, zone_ratios  # noqa: E402
from zfl.transformer import K1DetectorT, VerticalDetectorT, training_failed  # noqa: E402
from zfl.vertical import train_vertical, vertical_scores  # noqa: E402

FALLBACK_LR = 1e-4


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def fit_k1(ds, idx, cfg, stride, info: dict, key: str):
    t = time.time()
    base, k1 = train_k1(ds, idx, cfg, stride, det_cls=K1DetectorT)
    fb = training_failed(base.history["val"])
    if fb:
        base, k1 = train_k1(ds, idx, {**cfg, "lr": FALLBACK_LR}, stride, det_cls=K1DetectorT)
    ep = len(k1.history["val"])
    info[key] = {"seconds": time.time() - t, "epochs": ep, "first_fit_epochs": len(base.history["val"]),
                 "fallback_lr": FALLBACK_LR if fb else None, "history": k1.history}
    return k1


def main(seed: int, groups: set[str], eval_only: bool, smoke: bool) -> None:
    t0 = time.time()
    tag = "_smoke" if smoke else ""
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    log(f"data: rows={len(ds.frame)} windows={len(ds.end)} features={len(ds.features)}", t0)

    k1cfg = {**cfg["k1"], "seed": seed, "arch": "transformer"}
    if smoke:
        k1cfg["epochs"], k1cfg["recal_epochs"] = 1, 1
    zk1 = {**k1cfg, **zcfg["zone_k1"]}
    stride = int(cfg["window"]["train_stride"])
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    zones = {z: [ds.features.index(f) for f in tags] for z, tags in zone_tags.items()}
    names = list(zones)
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    asset_of_f = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml").feature_asset

    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    flags = inv.evaluate(ds.X)[ds.end]
    local = []
    for d in inv.inv:
        tags = d.get("actuators", []) + [d[k] for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        local.append(len({zone_of_f[t] for t in tags}) == 1)
    local = np.array(local)
    attacks = load_swat_attacks(cfg)
    pers = cfg["k1"]["persistence"]
    art = ZFL_ROOT / "artifacts"
    res = {"seed": seed, "tag": tag, "design": "14", "epochs": k1cfg["epochs"], "zones": zone_tags,
           "training": {}, "variants": {}}

    def ev(name, R, top, dz, fl, Rm=None, zR=None):
        if smoke:
            return
        res["variants"][name] = evaluate(ds, R, top, dz, fl, zone_of_f, asset_of_f, attacks, pers)
        res["variants"][f"{name}-mean"] = evaluate(ds, Rm, top, dz, fl, zone_of_f, asset_of_f, attacks, pers,
                                                   zone_R=zR)

    if "B" in groups:
        d0 = art / f"B0-T{tag}" / f"seed{seed}" / "central"
        b0 = K1DetectorT.load(d0) if eval_only else fit_k1(ds, idx_all, k1cfg, stride, res["training"], "B0-T")
        if not eval_only:
            b0.save(d0)
        log(f"B0-T ready, threshold {b0.threshold:.4f}, epochs {len(b0.history['val'])}", t0)
        if not smoke:
            R, top = zone_ratios(ds, [("all", b0)])
            res["variants"]["B0-T"] = evaluate(ds, R, top, ["all"], flags, zone_of_f, asset_of_f, attacks, pers)
            log("B0-T evaluated", t0)

        dets = []
        for z in names:
            dz = art / f"B1-T{tag}" / f"seed{seed}" / z
            k1 = K1DetectorT.load(dz) if eval_only else fit_k1(ds, zones[z], zk1, stride, res["training"], f"B1-T/{z}")
            if not eval_only:
                k1.save(dz)
            dets.append((z, k1))
            log(f"B1-T zone {z}: {len(zones[z])} tags, threshold {k1.threshold:.4f}, epochs {len(k1.history['val'])}", t0)
        if not smoke:
            R, top = zone_ratios(ds, dets)
            Rm = tag_mean_ratio(ds, R, dets, k1cfg["threshold_quantile"], k1cfg["threshold_margin"])
            ev("B1-T", R, top, names, flags[:, local], Rm, R)
            ev("B2-T", R, top, names, flags, Rm, R)
            log("B1-T/B2-T evaluated", t0)

    if "M" in groups:
        dm = art / f"M-T{tag}" / f"seed{seed}"
        if eval_only:
            v = VerticalDetectorT.load(dm)
        else:
            t = time.time()
            v = train_vertical(ds, zones, zk1, stride, det_cls=VerticalDetectorT)
            fb = training_failed(v.history["val"][:v.fit_lengths[0]])
            if fb:
                v = train_vertical(ds, zones, {**zk1, "lr": FALLBACK_LR}, stride, det_cls=VerticalDetectorT)
            res["training"]["M-T"] = {"seconds": time.time() - t, "epochs": len(v.history["val"]),
                                      "first_fit_epochs": v.fit_lengths[0],
                                      "fallback_lr": FALLBACK_LR if fb else None, "history": v.history}
            v.save(dm)
        log(f"M-T ready, epochs {len(v.history['val'])}, val loss {min(v.history['val']):.5f}", t0)
        if not smoke:
            R, Mr, top = vertical_scores(ds, v)
            dz = names + names
            ev("M-T", R, top, dz, flags[:, local], Mr, R)
            ev("M+inv-T", R, top, dz, flags, Mr, R)
            log("M-T/M+inv-T evaluated", t0)

    out = ZFL_ROOT / "results"
    out.mkdir(exist_ok=True)
    f = out / f"transformer{tag}_seed{seed}.json"
    old = json.loads(f.read_text()) if f.exists() and groups != {"B", "M"} else None
    if old:                                              # partial run (--variants B or M): keep the other group
        old["training"].update(res["training"])
        old["variants"].update(res["variants"])
        res = old
    f.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    for k, tr in res["training"].items():
        log(f"train {k}: {tr['seconds']:.0f}s, {tr['epochs']} epochs ({tr['seconds'] / max(1, tr['epochs']):.0f} s/epoch)"
            f"{', FALLBACK lr' if tr['fallback_lr'] else ''}", t0)
    for name, r in res["variants"].items():
        log(f"{name}: detected {r['detected']}/{r['attacks']}, FA/h {r['fa_per_hour']:.2f}, "
            f"@0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/{r['at_2.0']['detected']}", t0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--variants", default="B,M", help="B (B0-T, B1-T, B2-T) and/or M (M-T, M+inv-T)")
    ap.add_argument("--eval-only", action="store_true", help="load saved models, re-run the evaluation")
    ap.add_argument("--smoke", action="store_true", help="1 epoch, tag _smoke, timing only (DESIGN 14.6)")
    a = ap.parse_args()
    main(a.seed, set(a.variants.split(",")), a.eval_only, a.smoke)
