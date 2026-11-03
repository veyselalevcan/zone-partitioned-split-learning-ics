"""Evaluate K1, K2, decision fusion and XAI localisation; export evidence for K4.

K1 never sees attacks during training, so every attack is a valid K1 test case.
K2 is evaluated on attacks of the test split only (unseen attacks for SWaT).
XAI localisation compares K1 culprits with the ground-truth attack points (SWaT) or
the procedure's expected features (GRFICS), against a random-ranking baseline.

Usage:  python scripts/02_evaluate_detectors.py --config swat
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gradrl.config import load_config, load_yaml
from gradrl.data import NORMAL, build_dataset, load_scaler, load_swat_attacks, window_features
from gradrl.hazard import HazardIndex
from gradrl.invariants import InvariantSet
from gradrl.k2_local import FEATURES as LOCAL_FEATURES, K2Local
from gradrl.k1_detector import K1Detector, persistent_alarms
from gradrl.k2_classifier import K2Classifier
from gradrl.k3_graph import Topology


def expected_sets(cfg, ds) -> dict[int, set[str]]:
    """attack/episode id -> expected culprit features."""
    if cfg["dataset"]["type"] == "swat":
        return {a["id"]: set(a["points"]) & set(ds.features) for a in load_swat_attacks(cfg)}
    procs = load_yaml(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "procedures.yaml")["techniques"]
    out = {}
    for e in np.unique(ds.episode[ds.cls != NORMAL]):
        c = ds.cls[ds.episode == e][0]
        out[int(e)] = set(procs.get(c, {}).get("expected_features", []))
    return out


def main(config: str, k1_dir: str | None) -> None:
    cfg = load_config(config)
    art, res = cfg.artifacts_dir, cfg.results_dir
    ds = build_dataset(cfg, scaler=load_scaler(art / "scaler.joblib"))
    k1, k2 = K1Detector.load(art / k1_dir if k1_dir else art), K2Classifier.load(art)
    tag = f"_{k1_dir}" if k1_dir else ""
    topo = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml")
    feats, T = ds.features, ds.T
    period = float(cfg["dataset"]["sample_period_s"])
    n = len(ds.end)

    # ------------------------------------------------------------ score all windows (chunked)
    ratio = np.zeros(n, np.float32)
    top3 = np.zeros((n, 3), np.int16)
    probs = np.zeros((n, len(k2.classes)), np.float32)
    for idx, w in ds.chunks(np.arange(n)):
        s, c = k1.score(w)
        ratio[idx] = s / k1.threshold
        top3[idx] = np.argsort(-c, axis=1)[:, :3]
        probs[idx] = k2.predict_proba(k2.featurize(w))
    above = ratio > 1.0
    p = cfg["k1"]["persistence"]
    alarm = persistent_alarms(above, ds.episode, p["k"], p["n"])
    feat_asset = np.array([topo.feature_asset.get(f, "?") for f in feats])
    culprit_asset = feat_asset[top3[:, 0]]

    # ------------------------------------------------------------ invariant layer + K2-local
    k1_alarm = alarm.copy()
    inv_flags = np.zeros((n, 0), dtype=bool)
    ev_classes, ev_probs = list(k2.classes), probs
    local_out = {}
    if cfg.raw.get("invariants") and (art / "invariants.json").exists():
        inv = InvariantSet(cfg.resolve(cfg["invariants"]), feats).load_params(art / "invariants.json")
        inv_flags = inv.evaluate(ds.X)[ds.end]
        alarm = k1_alarm | inv_flags.any(1)
        if cfg["k2"].get("mode") == "local":
            kl = K2Local(feats, topo.feature_asset, cfg["k2"]["actuator_regex"], inv.meta, cfg["k2"]).load(art)
            al_idx = np.flatnonzero(alarm & (ds.split != "excluded"))
            LF = np.zeros((n, len(LOCAL_FEATURES)), np.float32)
            for idx, w in ds.chunks(al_idx):
                s, c = k1.score(w)
                f_, a_ = kl.featurize(c, s / k1.threshold, inv_flags[idx], ds.X[ds.end[idx]], w)
                LF[idx] = f_
                culprit_asset[idx] = a_
            ev_classes = [NORMAL] + kl.classes
            ev_probs = np.zeros((n, len(ev_classes)), np.float32)
            ev_probs[~alarm, 0] = 1.0
            ev_probs[al_idx, 1:] = kl.predict_proba(LF[al_idx])
            # leave-one-attack-out over every alarmed attack: generalisation to unseen attack points
            att_m = alarm & (ds.cls != NORMAL) & np.isin(ds.cls, kl.classes)
            ids = np.unique(ds.episode[att_m])
            hits, yt, yp = [], [], []
            for e_ in ids:
                tr_m = att_m & (ds.episode != e_)
                tr_i = np.concatenate([np.flatnonzero(tr_m & (ds.episode == o))[:400] for o in ids if o != e_])
                te_i = np.flatnonzero(att_m & (ds.episode == e_))
                m_ = K2Local(feats, topo.feature_asset, cfg["k2"]["actuator_regex"], inv.meta, cfg["k2"])
                m_.mode = kl.mode
                if len(set(ds.cls[tr_i])) < 2:
                    continue
                m_.fit(LF[tr_i], ds.cls[tr_i])
                pr = np.asarray(m_.classes)[m_.predict_proba(LF[te_i]).argmax(1)]
                v_, c_ = np.unique(pr, return_counts=True)
                hits.append(v_[c_.argmax()] == ds.cls[te_i][0])
                yt += list(ds.cls[te_i]); yp += list(pr)
            local_out["loao_attack_accuracy"] = float(np.mean(hits))
            local_out["loao_attacks"] = int(len(hits))
            local_out["loao_window_report"] = classification_report(yt, yp, output_dict=True, zero_division=0)
            gl = np.asarray(k2.classes)[probs[att_m].argmax(1)]
            local_out["global_k2_on_same_windows_accuracy"] = float(np.mean(gl == ds.cls[att_m]))
    out_local = local_out

    # hazard index on the last row of each window, excluding spoofed attack points
    haz = HazardIndex(cfg["k4"]["hazard"], feats, ds.scaler.center)
    per_var = haz.per_var(ds.X[ds.end])
    hazard = np.max(np.stack(list(per_var.values())), axis=0) if per_var else np.zeros(n)
    exp = expected_sets(cfg, ds)
    if cfg["dataset"]["type"] == "swat":
        for a in load_swat_attacks(cfg):
            keep = [v for v in per_var if v not in a["points"]]
            m = ds.attack == a["id"]
            hazard[m] = np.max(np.stack([per_var[v][m] for v in keep]), axis=0) if keep else 0.0

    out: dict = {"k1": {"threshold": k1.threshold}, "k2": {}, "fusion": {}, "xai": {}, "k2_local": out_local}

    # ------------------------------------------------------------ K1 false alarms
    nt = ds.mask("test", normal=True)
    hours = nt.sum() * period / 3600
    onsets = np.sum(np.diff(np.r_[0, alarm[nt].astype(int)]) == 1)
    out["k1"]["normal_test_k1_only"] = {"window_fpr_alarm": float(k1_alarm[nt].mean()),
        "false_alarm_onsets_per_hour": float(np.sum(np.diff(np.r_[0, k1_alarm[nt].astype(int)]) == 1) / hours),
        "attacks_detected": int(sum(k1_alarm[ds.episode == e].any() for e in np.unique(ds.episode[(ds.cls != NORMAL) & (ds.cls != "UNMATCHED")])))}
    out["k1"]["normal_test"] = {"windows": int(nt.sum()), "hours": round(hours, 2),
                                "window_fpr_raw": float(above[nt].mean()), "window_fpr_alarm": float(alarm[nt].mean()),
                                "false_alarm_onsets_per_hour": float(onsets / hours)}

    # ------------------------------------------------------------ per attack episode
    eps = []
    att_eps = [e for e in np.unique(ds.episode[(ds.cls != NORMAL) & (ds.cls != "UNMATCHED")])]
    for e in att_eps:
        idx = np.flatnonzero(ds.episode == e)
        aid = int(ds.attack[idx[0]]) if cfg["dataset"]["type"] == "swat" else int(e)
        first = np.flatnonzero(alarm[idx])
        al = idx[alarm[idx]]
        ex = exp.get(aid, set())
        ex_assets = {topo.feature_asset[f] for f in ex if f in topo.feature_asset}
        rec = {"attack": aid, "class": str(ds.cls[idx[0]]), "split": str(ds.split[idx[0]]), "windows": int(len(idx)),
               "detected": bool(len(first)), "window_recall": float(alarm[idx].mean()),
               "mttd_s": float((first[0] + T - 1) * period) if len(first) else None,
               "max_hazard": float(hazard[idx].max()), "expected_features": sorted(ex)}
        if len(al) and ex:
            t3 = top3[al]
            rec["xai_top1_feature"] = float(np.mean([feats[t[0]] in ex for t in t3]))
            rec["xai_top3_feature"] = float(np.mean([bool(ex & {feats[i] for i in t}) for t in t3]))
            rec["xai_top1_asset"] = float(np.mean(np.isin(culprit_asset[al], list(ex_assets))))
            vals, cnt = np.unique(culprit_asset[al], return_counts=True)
            rec["xai_most_common_asset"] = str(vals[cnt.argmax()])
            F = len(feats)
            rec["random_top1_feature"] = len(ex) / F
            rec["random_top1_asset"] = float(np.mean(np.isin(feat_asset, list(ex_assets))))
        eps.append(rec)
    out["k1"]["attacks"] = eps
    det = [e for e in eps]
    out["k1"]["summary"] = {
        "attacks": len(det), "detected": int(sum(e["detected"] for e in det)),
        "median_mttd_s": float(np.median([e["mttd_s"] for e in det if e["mttd_s"] is not None])),
        "mean_window_recall": float(np.mean([e["window_recall"] for e in det])),
    }
    loc = [e for e in eps if "xai_top1_asset" in e]
    out["xai"]["summary"] = {
        "attacks_scored": len(loc),
        "top1_feature": float(np.mean([e["xai_top1_feature"] for e in loc])) if loc else None,
        "top3_feature": float(np.mean([e["xai_top3_feature"] for e in loc])) if loc else None,
        "top1_asset": float(np.mean([e["xai_top1_asset"] for e in loc])) if loc else None,
        "random_top1_feature": float(np.mean([e["random_top1_feature"] for e in loc])) if loc else None,
        "random_top1_asset": float(np.mean([e["random_top1_asset"] for e in loc])) if loc else None,
    }

    # ------------------------------------------------------------ K2 on the test split
    rng = np.random.default_rng(0)
    te_att = np.flatnonzero(ds.mask("test", normal=False) & np.isin(ds.cls, k2.classes))
    te_nor = np.flatnonzero(ds.mask("test", normal=True))
    te_nor = rng.choice(te_nor, min(len(te_nor), 20000), replace=False)
    te = np.concatenate([te_nor, te_att])
    y_true, y_pred = ds.cls[te], np.asarray(k2.classes)[probs[te].argmax(1)]
    out["k2"]["report"] = classification_report(y_true, y_pred, labels=k2.classes, output_dict=True, zero_division=0)
    out["k2"]["confusion"] = {"labels": k2.classes, "matrix": confusion_matrix(y_true, y_pred, labels=k2.classes).tolist()}
    votes = {}
    for e in np.unique(ds.episode[te_att]):
        m = (ds.episode == e) & alarm
        if m.sum():
            lab = np.asarray(k2.classes)[probs[m].argmax(1)]
            v, c = np.unique(lab, return_counts=True)
            votes[int(ds.attack[m][0]) if cfg["dataset"]["type"] == "swat" else int(e)] = {
                "true": str(ds.cls[m][0]), "predicted": str(v[c.argmax()]), "share": float(c.max() / c.sum())}
    out["k2"]["test_attack_votes"] = votes

    # ------------------------------------------------------------ fusion on alarmed test attack windows
    final = np.asarray(ev_classes)[ev_probs.argmax(1)]
    final = np.where(final == NORMAL, "UNKNOWN", final)
    fus = {}
    for c in sorted(set(ds.cls[te_att])):
        m = (ds.cls == c) & (ds.split == "test") & alarm
        if m.sum():
            v, cnt = np.unique(final[m], return_counts=True)
            fus[c] = {str(a): int(b) for a, b in zip(v, cnt)}
    out["fusion"]["alarmed_test_windows_final_label"] = fus

    if k1_dir:                      # comparison run: metrics only
        (res / f"detectors{tag}.json").write_text(json.dumps(out, indent=2, default=str))
        print(json.dumps({"k1_normal_test": out["k1"]["normal_test"], "k1_summary": out["k1"]["summary"],
                          "xai_summary": out["xai"]["summary"]}, indent=2))
        return
    np.savez_compressed(art / "evidence.npz", episode=ds.episode, attack=ds.attack, cls=ds.cls, split=ds.split,
                        ratio=np.where(inv_flags.any(1), np.maximum(ratio, 10.0), ratio) if inv_flags.size else ratio,
                        alarm=alarm, probs=ev_probs, hazard=hazard.astype(np.float32),
                        culprit_asset=culprit_asset, classes=np.asarray(ev_classes))
    (res / "detectors.json").write_text(json.dumps(out, indent=2, default=str))

    print(json.dumps({"k1_only": out["k1"]["normal_test_k1_only"], "k1_plus_invariants_normal_test": out["k1"]["normal_test"],
                      "summary": out["k1"]["summary"], "xai_summary": out["xai"]["summary"],
                      "k2_local": {k: v for k, v in out_local.items() if k != "loao_window_report"}}, indent=2))
    r = out["k2"]["report"]
    print("[K2 test] " + "  ".join(f"{c}: F1={r[c]['f1-score']:.3f} (n={int(r[c]['support'])})" for c in k2.classes))
    print("[K2 test attacks]", json.dumps(votes))
    print("[fusion]", json.dumps(fus))
    for e in eps:
        print(f"  #{e['attack']:>3} {e['class']:12s} {e['split']:5s} det={e['detected']!s:5s} rec={e['window_recall']:.2f} "
              f"mttd={e['mttd_s']} haz={e['max_hazard']:.2f} xai_asset={e.get('xai_top1_asset', float('nan')):.2f} "
              f"({e.get('xai_most_common_asset', '-')}) exp={e['expected_features']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="swat")
    ap.add_argument("--k1-dir", default=None, help="evaluate an alternative K1 (e.g. k1_base) without exporting evidence")
    a = ap.parse_args()
    main(a.config, a.k1_dir)
