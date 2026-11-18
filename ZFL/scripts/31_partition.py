"""Partition ablation on SWaT 2015 (DESIGN.md 15.B), one seed and one partition per call.

  --partition r (1..5)  random partition: the 36 detector tags shuffled with numpy seed 1000 + r and cut in
                        zone order into groups of the stage-partition sizes (Z1 4, Z2 6, Z3 9, Z4 4, Z56 13);
                        trains B1-R<r> (zone-local LSTM-AEs) and M-R<r> (split learning with F), settings as B1 / M.
  --partition stage     reference: the saved B1 and M models (artifacts/B1, artifacts/M), re-evaluated
                        without invariant flags; no training.
All 15.B comparisons use the learned scores only (no invariants). Max aggregation; tag-mean also stored.

Models: ZFL/artifacts/PART<tag>/R<r>/<B1|M>/seed<s>/; results: ZFL/results/partition<tag>_<R<r>|stage>_seed<s>.json

Usage:  python scripts/31_partition.py --seed 42 --partition 1 [--eval-only]
        python scripts/31_partition.py --seed 42 --partition stage
        python scripts/31_partition.py --seed 42 --partition 1 --smoke   (1 epoch, timing only)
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
from gradrl.k1_detector import K1Detector  # noqa: E402

from zfl.baselines import evaluate, k1_inputs, tag_mean_ratio, train_k1, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, train_vertical, vertical_scores  # noqa: E402


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def random_partition(tags: list[str], sizes: list[int], r: int) -> dict[str, list[str]]:
    """15.B1: shuffle with numpy seed 1000 + r, cut in zone order."""
    perm = np.random.default_rng(1000 + r).permutation(len(tags))
    out, i = {}, 0
    for g, n in enumerate(sizes):
        out[f"G{g + 1}"] = [tags[j] for j in perm[i:i + n]]
        i += n
    return out


def main(seed: int, part: str, eval_only: bool, smoke: bool) -> None:
    t0 = time.time()
    tag = "_smoke" if smoke else ""
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    k1cfg = {**cfg["k1"], "seed": seed}
    if smoke:
        k1cfg["epochs"], k1cfg["recal_epochs"] = 1, 1
    zk1 = {**k1cfg, **zcfg["zone_k1"]}
    stride = int(cfg["window"]["train_stride"])
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    stage = partition([ds.features[i] for i in idx_all], zcfg)
    sizes = [len(v) for v in stage.values()]
    if part == "stage":
        groups, gof = stage, {f: zone_of(f, zcfg) for f in ds.features}
    else:
        r = int(part)
        groups = random_partition([ds.features[i] for i in idx_all], sizes, r)
        gof = {f: g for g, fs in groups.items() for f in fs}
    zones = {g: [ds.features.index(f) for f in fs] for g, fs in groups.items()}
    names = list(zones)
    attacks = load_swat_attacks(cfg)
    pers = cfg["k1"]["persistence"]
    noflags = np.zeros((len(ds.end), 0), bool)
    label = "stage" if part == "stage" else f"R{part}"
    out_path = ZFL_ROOT / "results" / f"partition{tag}_{label}_seed{seed}.json"
    res = {"seed": seed, "design": "15.B", "partition": label, "groups": groups, "sizes": sizes,
           "training": {}, "variants": {}}
    log(f"{label}: " + "; ".join(f"{g}({len(v)})" for g, v in groups.items()), t0)

    def save():
        out_path.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")

    def put(name, r):
        res["variants"][name] = r
        save()
        log(f"{name}: @0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/{r['at_2.0']['detected']}", t0)

    art = ZFL_ROOT / "artifacts"
    b1n, mn = ("B1", "M") if part == "stage" else (f"B1-{label}", f"M-{label}")
    dets = []
    for g, idx in zones.items():
        d = art / "B1" / f"seed{seed}" / g if part == "stage" else art / f"PART{tag}" / label / "B1" / f"seed{seed}" / g
        if part == "stage" or eval_only:
            k1 = K1Detector.load(d)
        else:
            t = time.time()
            k1 = train_k1(ds, idx, zk1, stride)[1]
            res["training"][f"B1/{g}"] = {"seconds": time.time() - t, "epochs": len(k1.history["val"])}
            k1.save(d)
        dets.append((g, k1))
    if not smoke:
        R, top = zone_ratios(ds, dets)
        put(b1n, evaluate(ds, R, top, names, noflags, gof, {}, attacks, pers))
        Rm = tag_mean_ratio(ds, R, dets, k1cfg["threshold_quantile"], k1cfg["threshold_margin"])
        put(f"{b1n}-mean", evaluate(ds, Rm, top, names, noflags, gof, {}, attacks, pers, zone_R=R))

    dm = art / "M" / f"seed{seed}" if part == "stage" else art / f"PART{tag}" / label / "M" / f"seed{seed}"
    if part == "stage" or eval_only:
        v = VerticalDetector.load(dm)
    else:
        t = time.time()
        v = train_vertical(ds, zones, zk1, stride)
        res["training"]["M"] = {"seconds": time.time() - t, "epochs": len(v.history["val"])}
        v.save(dm)
        log(f"M trained: {res['training']['M']['seconds']:.0f}s", t0)
    if not smoke:
        R, Mr, top = vertical_scores(ds, v)
        put(mn, evaluate(ds, R, top, names + names, noflags, gof, {}, attacks, pers))
        put(f"{mn}-mean", evaluate(ds, Mr, top, names + names, noflags, gof, {}, attacks, pers, zone_R=R))
    save()
    log("done", t0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--partition", required=True, help="1..5 (random, 15.B1) or stage (reference)")
    ap.add_argument("--eval-only", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if a.partition != "stage" and not 1 <= int(a.partition) <= 5:
        sys.exit("partition must be 1..5 or stage")
    main(a.seed, a.partition, a.eval_only, a.smoke)
