"""R10 diagnosis and gate G4 (DESIGN.md D11): do zone models transfer between SWaT sites?

Zone LSTM-AEs (B1 architecture, D2) are trained on one site's train normal and calibrated on its
val normal; the plant ratio is the max over zones (D5), alarms use the K1 persistence filter.
Metric: share of normal windows in alarm (window flag rate, the R10 quantity) and false alarms
per hour, on the last 15 % (test part) of the target site.

  transfer modes (source model -> target site)
    strict        source scaler and source thresholds
    own scaler    target scaler (fitted on target train normal), source thresholds
    own scaler + threshold   target scaler and per-zone calibration on target val normal
                             (= D11: personalised scaler and threshold, shared weights)
  short         R10 cause check: A10 model trained on 1.8 h and calibrated on the next 23 min,
                as the July-2019 site of v1 (2.6 h normal, 70/15/15), scored on A10 test
Sites: A10, A11 (zfl/sites.py), 2015 (normal week = train/val, attack-period normal = test; the
B1 seed models are reused). G4: flag rate <= 5 % between A10 and A11.

--drop AIT: diagnostic ablation without the analyser tags (drift, as rule revision 1 of the labels);
only A10 and A11, models trained fresh, results g4_check_noAIT_seed<s>.json.

Usage:  python scripts/10_g4_check.py --seed 42 [--drop AIT]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition  # noqa: E402

from gradrl.data import RobustScaler, build_dataset  # noqa: E402
from gradrl.k1_detector import K1Detector, persistent_alarms  # noqa: E402

from zfl.baselines import k1_inputs  # noqa: E402
from zfl.sites import load_site  # noqa: E402

G4_MAX = 0.05


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


class S:
    """Rows, window ends per split and window blocks of one site."""

    def __init__(self, name, X, ends: dict, block, T):
        self.name, self.X, self.ends, self.block, self.T = name, X, ends, block, T

    def scaler(self, sc_cfg) -> RobustScaler:
        tr = self.X[self.rows("train")]
        span = np.maximum(np.percentile(tr, 99.9, 0) - np.percentile(tr, 0.1, 0), 1.0)
        return RobustScaler.fit(tr, span, sc_cfg["floor_fraction_of_span"], sc_cfg["clip"])

    def rows(self, split):
        e = self.ends[split]
        return np.unique((e[:, None] + np.arange(-self.T + 1, 1)[None, :]).ravel())

    def windows(self, sc, e):
        return sc.transform(self.X)[e[:, None] + np.arange(-self.T + 1, 1)[None, :]]


def flag_rate(dets, site: S, sc, e, pers) -> dict:
    w = site.windows(sc, e)
    ratio = np.max([k1.score(w)[0] / k1.threshold for k1 in dets.values()], 0)
    blk = site.block[e]
    al = persistent_alarms(ratio > 1.0, blk, pers["k"], pers["n"])
    on = int(np.sum(np.diff(np.r_[0, al.astype(int)]) == 1))
    return {"flag_rate": float(al.mean()), "fa_per_hour": on / (len(e) / 3600),
            "ratio_p50": float(np.median(ratio)), "windows": len(e),
            "top_zone_share": {z: float(np.mean(np.argmax([dets[z].score(w)[0] / dets[z].threshold for z in dets], 0) == i))
                               for i, z in enumerate(dets)}}


def train_zones(site: S, sc, zones, kcfg, stride, train_e=None, val_e=None):
    tr = site.windows(sc, (site.ends["train"] if train_e is None else train_e)[::stride])
    va_e = site.ends["val"] if val_e is None else val_e
    va = site.windows(sc, va_e)
    out = {}
    for z, idx in zones.items():
        k1 = K1Detector(site.X.shape[1], dict(kcfg), idx).fit(tr, va[::stride], verbose=False)
        k1.calibrate(va)
        out[z] = k1
    return out


def main(seed: int, drop: str | None) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    T, pers, sc_cfg = ds.T, cfg["k1"]["persistence"], cfg["scaler"]
    stride = int(cfg["window"]["train_stride"])
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all if not (drop and ds.features[i].startswith(drop))], zcfg)
    zones = {z: [ds.features.index(f) for f in tags] for z, tags in zone_tags.items()}
    kcfg = {**cfg["k1"], **zcfg["zone_k1"], "seed": seed}

    sites = {"2015": S("2015", ds.X, {"train": ds.end[ds.mask("train", normal=True)],
                                      "val": ds.end[ds.mask("val", normal=True)],
                                      "test": ds.end[ds.mask("test", normal=True)]},
                       np.repeat(-1, len(ds.X)), T)}
    blk = np.full(len(ds.X), -1)
    blk[ds.end] = ds.episode
    sites["2015"].block = blk
    if drop:
        del sites["2015"]
    for name in ("A10", "A11"):
        s = load_site(name, ds.features)
        sites[name] = S(name, s.X, {k: s.ends(T, k) for k in ("train", "val", "test")}, s.block, T)
        log(f"{name}: {len(s.X)} rows, windows " + ", ".join(f"{k} {len(v)}" for k, v in sites[name].ends.items()), t0)
    scalers = {n: (ds.scaler if n == "2015" else s.scaler(sc_cfg)) for n, s in sites.items()}

    models = {} if drop else {"2015": {z: K1Detector.load(ZFL_ROOT / "artifacts" / "B1" / f"seed{seed}" / z) for z in zones}}
    for n in ("A10", "A11"):
        torch_seed(seed)
        models[n] = train_zones(sites[n], scalers[n], zones, kcfg, stride)
        log(f"zone models trained on {n}", t0)

    res = {"seed": seed, "drop": drop, "zones": zone_tags, "G4_max_flag_rate": G4_MAX, "transfer": {}}
    for src, dets in models.items():
        for tgt, site in sites.items():
            e = site.ends["test"]
            key = f"{src}->{tgt}"
            r = {"strict": flag_rate(dets, site, scalers[src], e, pers)}
            if src != tgt:
                r["own_scaler"] = flag_rate(dets, site, scalers[tgt], e, pers)
                keep = {z: (k1.mu.copy(), k1.threshold) for z, k1 in dets.items()}
                for k1 in dets.values():
                    k1.calibrate(site.windows(scalers[tgt], site.ends["val"]))
                r["own_scaler_threshold"] = flag_rate(dets, site, scalers[tgt], e, pers)
                for z, (mu, th) in keep.items():
                    dets[z].mu, dets[z].threshold = mu, th
            res["transfer"][key] = r
            log(f"{key}: " + ", ".join(f"{m} {v['flag_rate']:.3f} ({v['fa_per_hour']:.1f} FA/h)" for m, v in r.items()), t0)

    # R10 cause: short normal period at A10
    a = sites["A10"]
    tr_e, va_e = a.ends["train"][: int(1.8 * 3600)], a.ends["train"][int(1.8 * 3600): int(1.8 * 3600) + 23 * 60]
    torch_seed(seed)
    short = train_zones(a, scalers["A10"], zones, kcfg, stride, tr_e, va_e)
    res["short_A10"] = {"train_h": 1.8, "val_min": 23,
                        "A10_test": flag_rate(short, a, scalers["A10"], a.ends["test"], pers)}
    log(f"short A10 model on A10 test: {res['short_A10']['A10_test']['flag_rate']:.3f}", t0)

    g = [res["transfer"][k]["own_scaler_threshold"]["flag_rate"] for k in ("A10->A11", "A11->A10")]
    gs = [res["transfer"][k]["strict"]["flag_rate"] for k in ("A10->A11", "A11->A10")]
    res["G4"] = {"own_scaler_threshold": bool(max(g) <= G4_MAX), "strict": bool(max(gs) <= G4_MAX)}
    (ZFL_ROOT / "results" / f"g4_check{'_no' + drop if drop else ''}_seed{seed}.json").write_text(json.dumps(res, indent=1))
    log(f"G4 (D11 personalised) {res['G4']['own_scaler_threshold']}, strict {res['G4']['strict']}", t0)


def torch_seed(s: int) -> None:
    import torch
    torch.manual_seed(s)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--drop", default=None, help="tag prefix left out, e.g. AIT")
    a = ap.parse_args()
    main(a.seed, a.drop)
