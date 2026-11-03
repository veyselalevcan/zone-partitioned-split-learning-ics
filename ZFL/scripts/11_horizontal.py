"""Phase 6 / RQ6: per-zone FedAvg across SWaT sites for a 2015 plant with little data (DESIGN.md D11).

For each level L of the 2015 site's normal data (full = B1/B2 split, 16 h, 4 h) two variants of the
zone LSTM-AEs are trained:
  local-L   2015 site alone (B1 training: fit with early stopping)
  fed-L     FedAvg of the 2015 site with A10 and A11 (per zone, zfl/horizontal.py)
  fedper-L  as fed-L, output layer of each zone AE kept per site (FedPer protocol, DESIGN D11)
then the 2015 site maintains (D6: recalibration window, recal_epochs) and calibrates (D5) locally,
exactly as zfl.baselines.train_k1. Detection = zone max ratio + all 9 invariants (B2 rule), invariants
and scaler fitted on the level's own data. Evaluation as 01_baselines (36 attacks, operating curve).

Phase 8.3 (DESIGN 10): --config C0..C5 selects the FL setting (C0 = Phase 6); fed / fedper keys get the
config id unless C0 (e.g. fedC2-4), C1 also yields fedC1@25 / fedC1@50. Every round's validation losses
and the parameter counts (communication cost, 8.5) are stored in train_info.

Results: ZFL/results/horizontal<out>_seed<s>.json

Usage:  python scripts/11_horizontal.py --seed 42 [--levels full,16,4] [--variants local,fed,fedper]
                                        [--config C0] [--out _p8] [--rounds N (smoke)]
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition, zone_of  # noqa: E402

from gradrl.data import build_dataset, feature_spans, load_swat_attacks  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import K1Detector  # noqa: E402
from gradrl.k3_graph import Topology  # noqa: E402

from zfl.baselines import evaluate, k1_inputs, zone_ratios  # noqa: E402
from zfl.horizontal import site_scaler, train_federated  # noqa: E402
from zfl.sites import load_site  # noqa: E402

FL = {"max_rounds": 25, "local_epochs": 1, "patience": 4, "grad_clip": 1.5}   # v1 settings (Phase 6 protocol)
LONG = {"max_rounds": 100, "patience": 10}
CONFIGS = {                                                                     # DESIGN 8.3
    "C0": FL,
    "C1": {**FL, **LONG},
    "C2": {**FL, **LONG, "local_epochs": 3},
    "C3": {**FL, **LONG, "local_epochs": 5},
    "C4": {**FL, **LONG, "weights": "equal"},
    "C5": {**FL, **LONG, "prox_mu": 0.01},
}
CAPS = {"C1": (25, 50)}
VAL_FRAC = 0.15


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def windows(Xs: np.ndarray, ends: np.ndarray, T: int) -> np.ndarray:
    return Xs[ends[:, None] + np.arange(-T + 1, 1)[None, :]]


def main(seed: int, levels: list[str], variants: list[str], conf: str = "C0", out: str = "",
         rounds: int | None = None) -> None:
    fl = dict(CONFIGS[conf])
    if rounds:
        fl["max_rounds"] = rounds
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    T, stride, sc_cfg = ds.T, int(cfg["window"]["train_stride"]), cfg["scaler"]
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    zones = {z: [ds.features.index(f) for f in tags] for z, tags in zone_tags.items()}
    names = list(zones)
    zk1 = {**cfg["k1"], **zcfg["zone_k1"], "seed": seed}
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    asset_of_f = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml").feature_asset
    attacks = load_swat_attacks(cfg)
    pers = cfg["k1"]["persistence"]
    spans = feature_spans(cfg, ds.frame, ds.features)

    # other sites: own scaler, strided train / val windows per zone
    others = []
    for name in ("A10", "A11"):
        s = load_site(name, ds.features)
        tr_e, va_e = s.ends(T, "train"), s.ends(T, "val")
        sc = site_scaler(s.X[s.split == "train"], sc_cfg)
        Xs = sc.transform(s.X)
        others.append((name, windows(Xs, tr_e[::stride], T), windows(Xs, va_e[::stride], T)))
        log(f"{name}: train {len(tr_e[::stride])} / val {len(va_e[::stride])} windows (strided)", t0)

    trn_all = np.flatnonzero(ds.mask("train", normal=True))
    val_all = np.flatnonzero(ds.mask("val", normal=True))
    rc = np.flatnonzero(ds.mask("recal", normal=True))
    rs, rcl = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    out_path = ZFL_ROOT / "results" / f"horizontal{out}_seed{seed}.json"
    results = json.loads(out_path.read_text()) if out_path.exists() else {"seed": seed, "fl": FL, "variants": {}}
    results.setdefault("configs", {})[conf] = fl
    caps = CAPS.get(conf, ()) if not rounds else ((1, 2) if conf in CAPS else ())   # smoke: tiny caps

    for lev in levels:
        if lev == "full":
            tr, va = trn_all, val_all
            sc = ds.scaler
            inv_tr, inv_va = (rs == "train") & (rcl == "Normal"), (rs == "val") & (rcl == "Normal")
        else:
            sel = trn_all[: int(float(lev) * 3600)]
            cut = int(len(sel) * (1 - VAL_FRAC))
            tr, va = sel[:cut], sel[cut:]
            sc = site_scaler(ds.X[ds.end[tr]], sc_cfg, spans)
            inv_tr, inv_va = ds.end[tr], ds.end[va]
        ds.Xs = sc.transform(ds.X)
        inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
        inv.fit(ds.X[inv_tr], ds.X[inv_va])
        flags = inv.evaluate(ds.X)[ds.end]
        trw, vaw = ds.windows(tr[::stride]), ds.windows(va[::stride])
        mix = np.concatenate([tr[::stride * 4], rc[::max(1, stride // 2)]])
        mixw, mixv = ds.windows(mix), ds.windows(np.concatenate([va[::stride], rc[::stride]]))
        calw = ds.windows(np.concatenate([va, rc]))
        log(f"level {lev}: 2015 train {len(tr)} / val {len(va)} windows, invariants "
            f"{sum(inv.enabled.values())}/{len(inv.inv)}", t0)
        for var in variants:
            dets, info = {"": []}, {}
            for z, idx in zones.items():
                torch.manual_seed(seed)
                k1 = K1Detector(len(ds.features), dict(zk1), idx)
                versions = {"": k1}
                if var == "local":
                    k1.fit(trw, vaw, verbose=False)
                    info[z] = {"epochs": len(k1.history["val"]), "val": k1.history["val"]}
                else:
                    clients = [("2015", trw[..., idx], vaw[..., idx])] + [(n, a[..., idx], b[..., idx]) for n, a, b in others]
                    pers_p = ("out.",) if var == "fedper" else ()
                    hist, cap_states = train_federated(k1, clients, fl, seed, pers_p, caps)
                    sd = k1.model.state_dict()
                    info[z] = {"rounds": len(hist), "best_fed_val": min(h["fed_val"] for h in hist), "history": hist,
                               "clients": [c[0] for c in clients], "train_windows": [len(c[1]) for c in clients],
                               "params": int(sum(v.numel() for v in sd.values())),
                               "shared_params": int(sum(v.numel() for k, v in sd.items()
                                                        if not (pers_p and k.startswith(pers_p))))}
                    for c, st in cap_states.items():
                        kc = copy.deepcopy(k1)
                        kc.model.load_state_dict(st)
                        versions[f"@{c}"] = kc
                for suf, kv in versions.items():
                    kv.cfg = {**kv.cfg, "epochs": zk1["recal_epochs"]}
                    kv.fit(mixw, mixv, verbose=False)
                    kv.calibrate(calw)
                    dets.setdefault(suf, []).append((z, kv))
            for suf, dz in dets.items():
                R, top = zone_ratios(ds, dz)
                r = evaluate(ds, R, top, names, flags, zone_of_f, asset_of_f, attacks, pers)
                r["train_info"] = info
                r["config"] = conf if var != "local" else None
                key = f"{var}{'' if conf == 'C0' or var == 'local' else conf}{suf}-{lev}"
                results["variants"][key] = r
                out_path.write_text(json.dumps(results, indent=1, default=str))
                log(f"{key}: detected {r['detected']}/{r['attacks']}, FA/h {r['fa_per_hour']:.2f}, "
                    f"@0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/{r['at_2.0']['detected']}, "
                    f"mono@1 {r['mono_1.0']['detected']}, zone acc {r['zone_accuracy']}", t0)
    ds.Xs = ds.scaler.transform(ds.X)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--levels", default="full,16,4")
    ap.add_argument("--variants", default="local,fed")
    ap.add_argument("--config", default="C0", choices=list(CONFIGS))
    ap.add_argument("--out", default="", help="results file suffix, e.g. _p8")
    ap.add_argument("--rounds", type=int, default=None, help="override max rounds (smoke test)")
    a = ap.parse_args()
    main(a.seed, a.levels.split(","), a.variants.split(","), a.config, a.out, a.rounds)
