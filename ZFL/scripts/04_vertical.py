"""Train and evaluate M / M+inv / M-frozen for one seed (DESIGN.md 5.1, D3).

  M         zone AEs + fusion F trained jointly (split learning), only the 4 intra-zone invariants
  M+inv     same model + the 5 cross-zone invariants
  M-frozen  F trained on the frozen, maintained B1 zone AEs of the same seed (Decoupled-VFL ablation)
Each is evaluated with the D5 max aggregation and with the tag-mean aggregation (suffix -mean, G2).

Models: ZFL/artifacts/<M|M-frozen>/seed<s>/; results: ZFL/results/vertical_seed<s>.json

Usage:  python scripts/04_vertical.py --seed 42 [--epochs N] [--tag _smoke] [--eval-only]
        [--latent 16 --tag _d16]   (DESIGN 8.4; M-frozen then uses the B1_d16 zone AEs)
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

from zfl.baselines import evaluate, k1_inputs  # noqa: E402
from zfl.vertical import VerticalDetector, train_vertical, vertical_scores  # noqa: E402


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def main(seed: int, epochs: int | None, tag: str, eval_only: bool, latent: int | None = None) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    vcfg = {**cfg["k1"], **zcfg["zone_k1"], "seed": seed, **({"latent": latent} if latent else {})}
    if epochs:
        vcfg["epochs"], vcfg["recal_epochs"] = epochs, max(1, epochs // 4)
    stride = int(cfg["window"]["train_stride"])
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    zones = {z: [ds.features.index(f) for f in tags] for z, tags in zone_tags.items()}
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
    names = list(zones)
    results = {"seed": seed, "tag": tag, "epochs": vcfg["epochs"], "zones": zone_tags, "variants": {}, "models": {}}

    for model in ("M", "M-frozen"):
        d = art / f"{model}{tag}" / f"seed{seed}"
        if eval_only:
            v = VerticalDetector.load(d)
        else:
            states = None
            if model == "M-frozen":
                states = [K1Detector.load(art / f"B1{tag}" / f"seed{seed}" / z).model.state_dict() for z in names]
            v = train_vertical(ds, zones, vcfg, stride, frozen=model == "M-frozen", zone_states=states)
            v.save(d)
        log(f"{model} ready, epochs {len(v.history['val'])}, val loss {min(v.history['val']):.5f}", t0)
        R, Mr, top = vertical_scores(ds, v)
        results["models"][model] = {"epochs": len(v.history["val"]), "history": v.history}
        dz = names + names                       # columns: s_z for every zone, then c_z
        variants = [(model, flags[:, local])] + ([("M+inv", flags)] if model == "M" else [])
        for name, fl in variants:
            results["variants"][name] = evaluate(ds, R, top, dz, fl, zone_of_f, asset_of_f, attacks, pers)
            results["variants"][f"{name}-mean"] = evaluate(ds, Mr, top, dz, fl, zone_of_f, asset_of_f, attacks,
                                                           pers, zone_R=R)
        log(f"{model} evaluated", t0)

    out = ZFL_ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / f"vertical{tag}_seed{seed}.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
    for name, r in results["variants"].items():
        log(f"{name}: detected {r['detected']}/{r['attacks']} (K1 {r['k1_detected']}), FA/h {r['fa_per_hour']:.2f}, "
            f"@0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/{r['at_2.0']['detected']}, "
            f"zone acc {r['zone_accuracy']}, MTTD {r['median_mttd_s']}", t0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--epochs", type=int, default=None, help="override (smoke test)")
    ap.add_argument("--tag", default="", help="suffix for artifacts/results, e.g. _smoke")
    ap.add_argument("--eval-only", action="store_true")
    ap.add_argument("--latent", type=int, default=None, help="zone AE latent override (DESIGN 8.4)")
    a = ap.parse_args()
    main(a.seed, a.epochs, a.tag, a.eval_only, a.latent)
