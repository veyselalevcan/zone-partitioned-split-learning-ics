"""Train and evaluate B0 / B1 / B2 for one seed (DESIGN.md 5.1).

  B0  central K1 (GRAD-RL v2 settings) + all 9 invariants
  B1  one K1 per zone (hidden 32, latent 8), plant ratio = max over zones, only intra-zone invariants
  B2  B1 models + all 9 invariants (cross-zone ones need the explicit conduit signals of D4)
  B1-mean / B2-mean  same models, plant ratio = tag-mean aggregation (added at G2, DESIGN 5.5)

Models: ZFL/artifacts/<B0|B1>/seed<s>/<zone>/ (maintained); results: ZFL/results/baselines_seed<s>.json

Usage:  python scripts/01_baselines.py --seed 42 [--epochs N] [--tag smoke] [--eval-only]
        [--latent 16 --tag _d16]   (DESIGN 8.4: zone latent override; B0 is reused from the untagged run)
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
from gradrl.k1_detector import K1Detector  # noqa: E402
from gradrl.k3_graph import Topology  # noqa: E402

from zfl.baselines import evaluate, k1_inputs, tag_mean_ratio, train_k1, zone_ratios  # noqa: E402


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def main(seed: int, epochs: int | None, tag: str, eval_only: bool = False, latent: int | None = None) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    log(f"data: rows={len(ds.frame)} windows={len(ds.end)} features={len(ds.features)}", t0)

    k1cfg = {**cfg["k1"], "seed": seed}
    if epochs:
        k1cfg["epochs"], k1cfg["recal_epochs"] = epochs, max(1, epochs // 4)
    stride = int(cfg["window"]["train_stride"])
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zones = partition([ds.features[i] for i in idx_all], zcfg)
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    asset_of_f = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml").feature_asset
    log(f"K1 inputs={len(idx_all)}; zones: " + ", ".join(f"{z}={len(v)}" for z, v in zones.items()), t0)

    # invariants: fitted once on train normal (deterministic), split into intra- and cross-zone
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    inv_report = inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    flags = inv.evaluate(ds.X)[ds.end]
    inv_zones = []
    for d in inv.inv:
        tags = d.get("actuators", []) + [d[k] for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        inv_zones.append(sorted({zone_of_f[t] for t in tags}))
    local = np.array([len(z) == 1 for z in inv_zones])
    log(f"invariants enabled {sum(inv.enabled.values())}/{len(inv.inv)}; intra-zone {int(local.sum())}, "
        f"cross-zone {int((~local).sum())}", t0)

    art = ZFL_ROOT / "artifacts"
    attacks = load_swat_attacks(cfg)
    pers = cfg["k1"]["persistence"]
    results = {"seed": seed, "tag": tag, "epochs": k1cfg["epochs"],
               "invariants": {d["id"]: {"zones": z, "intra_zone": bool(l), **inv_report[d["id"]]}
                              for d, z, l in zip(inv.inv, inv_zones, local)},
               "zones": zones, "variants": {}}

    # B0: central
    b0_dir = art / f"B0{'' if latent else tag}" / f"seed{seed}" / "central"   # B0 does not depend on the zone latent
    if eval_only or (latent and (b0_dir / "k1_lstm_ae.pt").exists()):
        b0 = K1Detector.load(b0_dir)
    else:
        _, b0 = train_k1(ds, idx_all, k1cfg, stride)
        b0.save(b0_dir)
    log(f"B0 ready, threshold {b0.threshold:.4f}, epochs {len(b0.history['val'])}", t0)
    R, top = zone_ratios(ds, [("all", b0)])
    results["variants"]["B0"] = evaluate(ds, R, top, ["all"], flags, zone_of_f, asset_of_f, attacks, pers)
    log("B0 evaluated", t0)

    # B1/B2: zone-local
    zk1 = {**k1cfg, **zcfg["zone_k1"], **({"latent": latent} if latent else {})}
    dets = []
    for z, tags in zones.items():
        idx = [ds.features.index(f) for f in tags]
        if eval_only:
            k1 = K1Detector.load(art / f"B1{tag}" / f"seed{seed}" / z)
        else:
            _, k1 = train_k1(ds, idx, zk1, stride)
            k1.save(art / f"B1{tag}" / f"seed{seed}" / z)
        dets.append((z, k1))
        log(f"B1 zone {z}: {len(idx)} tags, threshold {k1.threshold:.4f}, epochs {len(k1.history['val'])}", t0)
    R, top = zone_ratios(ds, dets)
    names = [z for z, _ in dets]
    results["variants"]["B1"] = evaluate(ds, R, top, names, flags[:, local], zone_of_f, asset_of_f, attacks, pers)
    results["variants"]["B2"] = evaluate(ds, R, top, names, flags, zone_of_f, asset_of_f, attacks, pers)
    Rm = tag_mean_ratio(ds, R, dets, k1cfg["threshold_quantile"], k1cfg["threshold_margin"])
    results["variants"]["B1-mean"] = evaluate(ds, Rm, top, names, flags[:, local], zone_of_f, asset_of_f, attacks,
                                              pers, zone_R=R)
    results["variants"]["B2-mean"] = evaluate(ds, Rm, top, names, flags, zone_of_f, asset_of_f, attacks, pers,
                                              zone_R=R)
    log("B1/B2 evaluated", t0)

    out = ZFL_ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / f"baselines{tag}_seed{seed}.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
    for v, r in results["variants"].items():
        log(f"{v}: detected {r['detected']}/{r['attacks']} (K1 {r['k1_detected']}), FA/h {r['fa_per_hour']:.2f}, "
            f"@0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/{r['at_2.0']['detected']}, "
            f"zone acc {r['zone_accuracy']}, MTTD {r['median_mttd_s']}", t0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--epochs", type=int, default=None, help="override (smoke test)")
    ap.add_argument("--tag", default="", help="suffix for artifacts/results, e.g. _smoke")
    ap.add_argument("--eval-only", action="store_true", help="load saved models, re-run the evaluation")
    ap.add_argument("--latent", type=int, default=None, help="zone AE latent override (DESIGN 8.4)")
    a = ap.parse_args()
    main(a.seed, a.epochs, a.tag, a.eval_only, a.latent)
