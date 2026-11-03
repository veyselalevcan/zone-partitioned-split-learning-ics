"""Train K1 (LSTM-AE, normal data only) and K2 (XGBoost, train-split attacks + normal).

Usage:  python scripts/01_train_detectors.py --config swat
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gradrl.config import load_config
from gradrl.data import build_dataset, save_scaler
from gradrl.k1_detector import K1Detector
from gradrl.k2_classifier import K2Classifier


def k2_indices(ds, split: str, normal_max: int, stride: int, cap: int, rng) -> np.ndarray:
    idx_n = np.flatnonzero(ds.mask(split, normal=True))
    if len(idx_n) > normal_max:
        idx_n = np.sort(rng.choice(idx_n, normal_max, replace=False))
    parts = [idx_n]
    att = ds.mask(split, normal=False) & np.isin(ds.cls, ds.classes)
    for a in np.unique(ds.episode[att]):
        idx = np.flatnonzero(att & (ds.episode == a))[::stride]
        if len(idx) > cap:
            idx = idx[np.linspace(0, len(idx) - 1, cap).astype(int)]
        parts.append(idx)
    return np.concatenate(parts)


def main(config: str) -> None:
    cfg = load_config(config)
    art = cfg.artifacts_dir
    t0 = time.time()
    ds = build_dataset(cfg)
    save_scaler(ds.scaler, art / "scaler.joblib")
    (art / "features.json").write_text(json.dumps(ds.features))
    print(f"[data] rows={len(ds.frame)} windows={len(ds.end)} features={len(ds.features)} "
          f"K2 classes={ds.classes} ({time.time() - t0:.0f}s)")

    # ---------------------------------------------------------------- K1
    stride = int(cfg["window"]["train_stride"])
    tr = ds.windows(np.flatnonzero(ds.mask("train", normal=True))[::stride])
    va = ds.windows(np.flatnonzero(ds.mask("val", normal=True))[::stride])
    # K1 cannot model features that never vary in normal training data, nor features
    # listed in k1.exclude_features (regime-dependent, see config).
    trn = ds.X[ds.end[ds.mask("train", normal=True)]]
    const = {f for f, sd in zip(ds.features, trn.std(0)) if sd == 0}
    excl = const | set(cfg["k1"].get("exclude_features", []))
    k1_idx = [i for i, f in enumerate(ds.features) if f not in excl]
    print(f"[K1] train windows={len(tr)} val windows={len(va)} inputs={len(k1_idx)} excluded={sorted(excl)}")
    t0 = time.time()
    k1 = K1Detector(len(ds.features), cfg["k1"], k1_idx).fit(tr, va)
    val_all = np.flatnonzero(ds.mask("val", normal=True))
    k1.calibrate(ds.windows(val_all))
    k1.save(art / "k1_base")
    print(f"[K1] base threshold={k1.threshold:.4f} ({time.time() - t0:.0f}s)")
    rc = np.flatnonzero(ds.mask("recal", normal=True))
    if len(rc):
        # fine-tune on the confirmed new-regime normal data mixed with the original regime
        mix = np.concatenate([np.flatnonzero(ds.mask("train", normal=True))[::stride * 4], rc[::max(1, stride // 2)]])
        k1.cfg = {**k1.cfg, "epochs": cfg["k1"]["recal_epochs"]}
        k1.fit(ds.windows(mix), ds.windows(np.concatenate([val_all[::stride], rc[::stride]])))
        k1.calibrate(ds.windows(np.concatenate([val_all, rc])))
        print(f"[K1] after maintenance on {len(rc)} new-regime windows: threshold={k1.threshold:.4f}")
    k1.save(art)
    del tr, va

    # ---------------------------------------------------------------- K2
    s, rng = cfg["split"], np.random.default_rng(cfg["k2"]["seed"])
    itr = k2_indices(ds, "train", s["k2_normal_train_max"], s["k2_attack_stride"], s["k2_max_windows_per_attack"], rng)
    rc = np.flatnonzero(ds.mask("recal", normal=True))
    if len(rc):
        itr = np.concatenate([itr, rc[:: max(1, len(rc) // 5000)]])
    iva = k2_indices(ds, "val", s["k2_normal_train_max"] // 2, s["k2_attack_stride"], s["k2_max_windows_per_attack"], rng)
    k2_excl = set(cfg["k2"].get("exclude_features", []))
    k2 = K2Classifier(ds.classes, ds.features, cfg["k2"], [i for i, f in enumerate(ds.features) if f not in k2_excl])
    Xtr, Xva = k2.featurize(ds.windows(itr)), k2.featurize(ds.windows(iva))
    k2.fit(Xtr, ds.cls[itr], Xva, ds.cls[iva])
    k2.save(art)
    print(f"[K2] train={len(itr)} val={len(iva)} best_iteration={k2.model.best_iteration}")

    # ---------------------------------------------------------------- invariants + K2-local
    local = {}
    if cfg.raw.get("invariants"):
        from gradrl.invariants import InvariantSet
        from gradrl.k2_local import K2Local
        from gradrl.k3_graph import Topology
        inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
        rs, rc_ = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
        local["invariants"] = inv.fit(ds.X[(rs == "train") & (rc_ == "Normal")], ds.X[(rs == "val") & (rc_ == "Normal")])
        inv.save(art / "invariants.json")
        print(f"[INV] enabled {sum(inv.enabled.values())}/{len(inv.enabled)}")
        if cfg["k2"].get("mode") == "local":
            topo = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml")
            kl = K2Local(ds.features, topo.feature_asset, cfg["k2"]["actuator_regex"], inv.meta, cfg["k2"])
            kl.fit_modes(ds.X[(rs == "train") & (rc_ == "Normal")])
            flags = inv.evaluate(ds.X)[ds.end]
            sel = np.flatnonzero(np.isin(ds.split, ["train"]) & np.isin(ds.cls, ds.classes) & (ds.cls != "Normal"))
            Xf, ys = [], []
            for idx, w in ds.chunks(sel):
                sc, ct = k1.score(w)
                r = sc / k1.threshold
                keep = (r > 1.0) | flags[idx].any(1)            # K2-local only runs on alarms
                if keep.any():
                    f_, _ = kl.featurize(ct[keep], r[keep], flags[idx][keep], ds.X[ds.end[idx][keep]], w[keep])
                    Xf.append(f_)
                    ys.append(ds.cls[idx][keep])
            Xf, ys = np.concatenate(Xf), np.concatenate(ys)
            kl.fit(Xf, ys)
            kl.save(art)
            local["k2_local"] = {"train_windows": int(len(ys)), "classes": kl.classes}
            print(f"[K2-local] trained on {len(ys)} alarmed attack windows, classes={kl.classes}")

    (art / "train_summary.json").write_text(json.dumps({"local": local,
        "k2_classes": ds.classes, "k1_threshold": k1.threshold, "k1_epochs": len(k1.history["val"]),
        "k2_best_iteration": int(k2.model.best_iteration),
        "windows": {f"{c}/{sp}": int(((ds.cls == c) & (ds.split == sp)).sum())
                    for c in sorted(set(ds.cls)) for sp in sorted(set(ds.split))},
    }, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="swat")
    main(ap.parse_args().config)
