"""Resilience and leakage of M+inv (DESIGN.md D8, D9, D10; RQ4, RQ5; H3, H4, H5 of 5.5).

  d8   single-zone dropout. Zone z offline: its embedding is replaced by the learned "missing" token,
       s_z and c_z are not available, invariants that need a zone-z tag are off. Thresholds are
       recalibrated for the degraded mode on validation + recalibration normal (D5 rule, no attack
       data). Detection at 1 FA/h vs full M+inv.
       "Evidence only in z" (H3 bound): attacks full M+inv detects at its 1 FA/h multiplier, but no
       longer detects at the same multiplier when the full model's s_z, c_z columns and the zone-z
       invariants are removed. H3: lost <= evidence-only-in-z, per zone.
  d9   falsified zone. Case 1: dataset spoofing attacks (T0856) with one target zone, the zone reports
       falsified sensor values. Case 2: conduit replay, for every attack with one target zone: during
       the attack the zone's tags (hence h_z, s_z, its flags and the explicit conduit signals it sends)
       are replaced by the zone's own data just before the attack (tiled if the normal gap is shorter).
       Metrics: detection at the full model's 1 FA/h multiplier (normal rows are unchanged, so the
       FA rate is unchanged) and whether the falsified zone has the highest mean c_z ratio over the
       attack windows. H4: ranked first in >= 70 % of the cases.
  d10  inversion attacker at L3: MLP (64, 64) from h_z to zone z's scaled tags at the window's last
       step, trained on 100 % / 10 % (random) of train-normal windows, scored on test-period windows
       (normal + attacks, every 10th) and train/val attack windows. R^2 per tag, mean per zone.
       Option: Gaussian noise on h_z (std = k x mean std of h_z on train normal, k in 0.5/1/2),
       seen by the attacker and by L3; detection at 1 FA/h with thresholds recalibrated under noise.
       H5: every zone's mean R^2 <= 0.5 (100 % case) with <= 1 attack lost at 1 FA/h.

Results: ZFL/results/resilience_seed<s>.json

Usage:  python scripts/08_resilience.py --seed 42 [--parts d8,d9,d10]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition, zone_of  # noqa: E402

from gradrl.data import build_dataset, load_swat_attacks  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import persistent_alarms  # noqa: E402
from gradrl.k3_graph import Topology  # noqa: E402

from zfl.baselines import evaluate, k1_inputs  # noqa: E402
from zfl.vertical import VerticalDetector  # noqa: E402

NOISE_K = (0.5, 1.0, 2.0)
INV_MARGIN = 3600       # raw rows before an attack given to the invariants (balance windows, hold)


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def main(seed: int, parts: list[str], tag: str = "") -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    zones = {z: [ds.features.index(f) for f in tags] for z, tags in zone_tags.items()}
    names = list(zones)
    Z = len(names)
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    asset_of_f = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml").feature_asset
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    flags = inv.evaluate(ds.X)[ds.end]
    inv_zones = []
    for d in inv.inv:
        tags = d.get("actuators", []) + [d[k] for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        inv_zones.append({zone_of_f[t] for t in tags})
    attacks = load_swat_attacks(cfg)
    pers = cfg["k1"]["persistence"]
    lab = pd.read_csv(ZFL_ROOT.parent / "labels" / "cross_stage_2015.csv").set_index("id")
    mdir = ZFL_ROOT / "artifacts" / f"M{tag}" / f"seed{seed}"          # tag _d16: DESIGN 8.4
    dz = names + names
    cal = np.flatnonzero(ds.mask("val", normal=True) | ds.mask("recal", normal=True))
    # only these windows enter the metrics (attacks of every split, test normal, calibration)
    rows = np.flatnonzero(np.isin(ds.split, ["val", "recal", "test"]) | (ds.attack >= 0))

    def scores(v: VerticalDetector):
        R = np.zeros((len(ds.end), 2 * Z), np.float32)
        top = np.zeros(len(ds.end), np.int16)
        for idx, w in ds.chunks(rows):
            R[idx], _, top[idx] = v.score(w)
        return R, top

    def ev(R, top, fl):
        return evaluate(ds, R, top, dz, fl, zone_of_f, asset_of_f, attacks, pers)

    def at_m(res, m):
        return set(next(c for c in res["curve"] if abs(c["m"] - m) < 1e-9)["detected_ids"])

    out_path = ZFL_ROOT / "results" / f"resilience{tag}_seed{seed}.json"
    out = json.loads(out_path.read_text()) if out_path.exists() else {}
    out["seed"] = seed

    v0 = VerticalDetector.load(mdir)
    R0, top0 = scores(v0)
    full = ev(R0, top0, flags)
    m1 = full["at_1.0"]["m"]
    full1 = set(full["at_1.0"]["detected_ids"])
    out["full"] = {"m_1fa": m1, "detected_1fa": sorted(full1), "detected_default": full["detected"],
                   "fa_per_hour_default": full["fa_per_hour"]}
    log(f"full M+inv: {len(full1)} at 1 FA/h (m {m1:.3f}), default {full['detected']}, "
        f"FA/h {full['fa_per_hour']:.2f}", t0)

    if "d8" in parts:
        res = {}
        for zi, z in enumerate(names):
            fl = flags[:, [z not in s for s in inv_zones]]
            Rr = R0.copy()
            Rr[:, [zi, Z + zi]] = 0.0
            only = full1 - at_m(ev(Rr, top0, fl), m1)
            v = VerticalDetector.load(mdir)
            v.absent = (zi,)
            v.calibrate(ds.windows(cal))
            Rz, topz = scores(v)
            Rz[:, [zi, Z + zi]] = 0.0
            dg = ev(Rz, topz, fl)
            d1 = set(dg["at_1.0"]["detected_ids"])
            lost, gained = full1 - d1, d1 - full1
            res[z] = {"detected_1fa": len(d1), "m_1fa": dg["at_1.0"]["m"], "lost": sorted(lost),
                      "gained": sorted(gained), "evidence_only_in_zone": sorted(only),
                      "lost_not_explained": sorted(lost - only), "detected_default": dg["detected"],
                      "fa_per_hour_default": dg["fa_per_hour"], "invariants_off": int((~np.array(
                          [z not in s for s in inv_zones])).sum()),
                      "H3": len(lost) <= len(only)}
            log(f"d8 {z} offline: {len(d1)} at 1 FA/h, lost {sorted(lost)}, gained {sorted(gained)}, "
                f"only-in-zone {sorted(only)}, H3 {res[z]['H3']}", t0)
        out["d8"] = res
        out_path.write_text(json.dumps(out, indent=1, default=str))

    if "d9" in parts:
        frame_att = ds.frame["_attack"].to_numpy()
        single = {i: lab.loc[i, "target_zones"] for i in lab.index
                  if isinstance(lab.loc[i, "target_zones"], str) and ";" not in lab.loc[i, "target_zones"]
                  and (ds.attack == i).any()}
        k, n = pers["k"], pers["n"]

        def c_first(R, w):
            return names[int(R[w, Z:].mean(0).argmax())]

        case1 = {}
        for a, z in single.items():
            if lab.loc[a, "technique"] != "T0856":
                continue
            w = np.flatnonzero(ds.attack == a)
            case1[a] = {"zone": z, "c_first": c_first(R0, w), "detected_1fa": a in full1}
        zc = {z: [ds.features.index(f) for f in ds.features if zone_of_f[f] == z] for z in names}
        case2 = {}
        for a, z in single.items():
            r = np.flatnonzero(frame_att == a)
            r0, r1 = int(r.min()), int(r.max())
            prev = np.flatnonzero(frame_att[:r0] >= 0)
            gap = r0 - (int(prev.max()) + 1 if len(prev) else 0)
            P = min(r1 - r0 + 1, gap)
            if P < 60:                   # no normal data of the zone right before the attack to replay
                case2[a] = {"zone": z, "skipped": f"normal gap {gap} rows"}
                continue
            src = r0 - P + (np.arange(r1 - r0 + 1) % P)
            cols = zc[z]
            keep_s, keep_x = ds.Xs[r0:r1 + 1][:, cols].copy(), ds.X[r0:r1 + 1][:, cols].copy()
            ds.Xs[r0:r1 + 1, cols] = ds.Xs[src][:, cols]
            ds.X[r0:r1 + 1, cols] = ds.X[src][:, cols]
            w = np.flatnonzero((ds.end >= r0) & (ds.end <= r1))
            R2, fl2 = R0.copy(), flags.copy()
            R2[w] = v0.score(ds.windows(w))[0]
            lo = max(0, r0 - INV_MARGIN)
            fl2[w] = inv.evaluate(ds.X[lo:r1 + 1])[ds.end[w] - lo]
            ds.Xs[r0:r1 + 1, cols], ds.X[r0:r1 + 1, cols] = keep_s, keep_x
            sl = np.arange(max(0, w.min() - 4 * n), w.max() + 1)
            al = persistent_alarms(R2[sl].max(1) > m1, ds.episode[sl], k, n) | fl2[sl].any(1)
            case2[a] = {"zone": z, "replay_rows": int(r1 - r0 + 1), "replay_period": int(P),
                        "detected_full_1fa": a in full1, "detected_replay_1fa": bool(al[np.isin(sl, w)].any()),
                        "c_first_full": c_first(R0, w), "c_first_replay": c_first(R2, w),
                        "s_z_alarm_share_replay": float((R2[w, names.index(z)] > m1).mean()),
                        "inv_detected_replay": bool(fl2[w].any())}
        done = {i: x for i, x in case2.items() if "skipped" not in x}
        share = lambda d, key: float(np.mean([x[key] == x["zone"] for x in d.values()])) if d else None  # noqa: E731
        out["d9"] = {"case1_spoofing": case1, "case2_replay": case2,
                     "case1_c_first_share": share(case1, "c_first"),
                     "case2_c_first_share": share(done, "c_first_replay"),
                     "case2_detected_full": int(sum(x["detected_full_1fa"] for x in done.values())),
                     "case2_detected_replay": int(sum(x["detected_replay_1fa"] for x in done.values())),
                     "H4": (share(case1, "c_first") or 0) >= 0.7 and (share(done, "c_first_replay") or 0) >= 0.7}
        log(f"d9 case1 {len(case1)} spoofing attacks, c_z first {out['d9']['case1_c_first_share']:.2f}; "
            f"case2 {len(done)} replays, c_z first {out['d9']['case2_c_first_share']:.2f}, detected "
            f"{out['d9']['case2_detected_full']} -> {out['d9']['case2_detected_replay']}", t0)

    if "d10" in parts:
        stride = int(cfg["window"]["train_stride"])
        trn = np.flatnonzero(ds.mask("train", normal=True))[::stride]
        te = np.flatnonzero((ds.split == "test") | (ds.attack >= 0))[::10]

        def emb(idx):
            parts_ = [v0.embeddings(w) for _, w in ds.chunks(idx)]
            return [np.concatenate([p[z] for p in parts_]) for z in range(Z)]
        Htr, Hte = emb(trn), emb(te)
        rng = np.random.default_rng(seed)
        sub = rng.choice(len(trn), len(trn) // 10, replace=False)
        sd = [float(h.std(0).mean()) for h in Htr]
        res = {"train_windows": len(trn), "eval_windows": len(te), "h_std": dict(zip(names, sd)), "r2": {}, "noise": {}}
        for kk in (0.0, *NOISE_K):
            r2k = {}
            for zi, z in enumerate(names):
                ytr, yte = ds.Xs[ds.end[trn]][:, zones[z]], ds.Xs[ds.end[te]][:, zones[z]]
                xtr = Htr[zi] + kk * sd[zi] * rng.standard_normal(Htr[zi].shape)
                xte = Hte[zi] + kk * sd[zi] * rng.standard_normal(Hte[zi].shape)
                r2k[z] = {}
                for frac, sel in (("100%", np.arange(len(trn))), ("10%", sub)):
                    mlp = make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 64), early_stopping=True,
                                                                       max_iter=200, random_state=seed))
                    mlp.fit(xtr[sel], ytr[sel])
                    r = r2_score(yte, mlp.predict(xte), multioutput="raw_values")
                    r2k[z][frac] = {"mean": float(r.mean()), "per_tag": dict(zip(zone_tags[z], map(float, r)))}
            res["r2"][f"{kk:g}"] = r2k
            log(f"d10 k={kk:g}: mean R2 (100%) " + ", ".join(f"{z} {r2k[z]['100%']['mean']:.2f}" for z in names), t0)
            if kk > 0:
                v = VerticalDetector.load(mdir)
                v.noise = [kk * s for s in sd]
                torch.manual_seed(seed)
                v.calibrate(ds.windows(cal))
                torch.manual_seed(seed + 1)
                Rn, topn = scores(v)
                dn = set(ev(Rn, topn, flags)["at_1.0"]["detected_ids"])
                res["noise"][f"{kk:g}"] = {"detected_1fa": len(dn), "lost": sorted(full1 - dn),
                                           "gained": sorted(dn - full1)}
                log(f"d10 k={kk:g}: {len(dn)} at 1 FA/h, lost {sorted(full1 - dn)}", t0)
        ok = [kk for kk in ("0", *map(lambda x: f"{x:g}", NOISE_K))
              if all(res["r2"][kk][z]["100%"]["mean"] <= 0.5 for z in names)
              and (kk == "0" or len(res["noise"][kk]["lost"]) <= 1)]
        res["H5_k"] = ok[0] if ok else None
        res["H5"] = bool(ok)
        out["d10"] = res

    out_path.write_text(json.dumps(out, indent=1, default=str))
    log(f"saved {out_path.name}", t0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--parts", default="d8,d9,d10")
    ap.add_argument("--tag", default="", help="model / results suffix, e.g. _d16")
    a = ap.parse_args()
    main(a.seed, a.parts.split(","), a.tag)
