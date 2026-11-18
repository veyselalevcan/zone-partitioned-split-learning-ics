"""Leakage extensions (DESIGN.md 16.C), saved Split-Fusion models (M; the embeddings of M+inv are the same), k = 0.

Same data as the D10 attacker of scripts/08_resilience.py: train on embeddings of training-normal windows
(train stride), evaluate on every 10th test-period window (normal and attack); target = the zone's scaled
tags at the window's last step.
  1 per-tag R^2 of the D10 MLP attacker (read from results/resilience_seed*.json, k = 0, 100 %)
  2 actuator states (P*, MV*): accuracy and balanced accuracy of the state nearest to the MLP prediction,
    against the majority-class baseline
  3 HistGradientBoostingRegressor (defaults, one model per tag) on the same embeddings
  4 temporal MLP on the concatenation of the embeddings of the last 5 windows (stride 1)
R^2 is clipped at 0 per tag before the zone mean, as in D10.

Usage:  python scripts/36_leakage_ext.py --seed 42   -> results/leakage_ext_seed42.json
        python scripts/36_leakage_ext.py --summary   -> results/leakage_ext_summary.{md,json}
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import balanced_accuracy_score, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition  # noqa: E402

from gradrl.data import build_dataset  # noqa: E402
from zfl.baselines import k1_inputs  # noqa: E402
from zfl.vertical import VerticalDetector  # noqa: E402

SEEDS = (42, 43, 44, 45, 46)
RES = ZFL_ROOT / "results"
LAGS = 5


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def mlp(seed: int):
    return make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 64), early_stopping=True,
                                                        max_iter=200, random_state=seed))


def zmean(r: np.ndarray) -> float:
    return float(np.clip(r, 0, None).mean())


def run(seed: int) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    zones = {z: [ds.features.index(f) for f in tags] for z, tags in zone_tags.items()}
    names = list(zones)
    v = VerticalDetector.load(ZFL_ROOT / "artifacts" / "M" / f"seed{seed}")
    stride = int(cfg["window"]["train_stride"])
    trn = np.flatnonzero(ds.mask("train", normal=True))[::stride]
    te = np.flatnonzero((ds.split == "test") | (ds.attack >= 0))[::10]
    # lagged indices must stay inside the same episode
    ok = lambda idx: idx[(idx >= LAGS - 1) & (ds.episode[np.maximum(idx - LAGS + 1, 0)] == ds.episode[idx])]  # noqa: E731
    trn, te = ok(trn), ok(te)

    def emb(idx):
        parts = [v.embeddings(w) for _, w in ds.chunks(idx)]
        return [np.concatenate([p[z] for p in parts]) for z in range(len(names))]

    H = {lag: (emb(trn - lag), emb(te - lag)) for lag in range(LAGS)}
    log(f"seed {seed}: embeddings for {len(trn)} train and {len(te)} eval windows, {LAGS} lags", t0)
    stored = json.loads((RES / f"resilience_seed{seed}.json").read_text(encoding="utf-8"))["d10"]["r2"]["0"]
    out = {"seed": seed, "train_windows": int(len(trn)), "eval_windows": int(len(te)), "zones": {}}
    for zi, z in enumerate(names):
        tags = zone_tags[z]
        ytr, yte = ds.Xs[ds.end[trn]][:, zones[z]], ds.Xs[ds.end[te]][:, zones[z]]
        xtr, xte = H[0][0][zi], H[0][1][zi]
        m = mlp(seed).fit(xtr, ytr)
        pred = m.predict(xte)
        r_mlp = r2_score(yte, pred, multioutput="raw_values")
        r_hgb = np.array([r2_score(yte[:, j], HistGradientBoostingRegressor(random_state=seed).fit(xtr, ytr[:, j]).predict(xte))
                          for j in range(len(tags))])
        xtr5 = np.concatenate([H[lag][0][zi] for lag in range(LAGS)], 1)
        xte5 = np.concatenate([H[lag][1][zi] for lag in range(LAGS)], 1)
        r_tmp = r2_score(yte, mlp(seed).fit(xtr5, ytr).predict(xte5), multioutput="raw_values")
        act = {}
        for j, t in enumerate(tags):
            if not (t.startswith("P") or t.startswith("MV")):
                continue
            levels = np.unique(ytr[:, j])
            if not 2 <= len(levels) <= 3:
                continue
            near = lambda y: np.abs(y[:, None] - levels[None, :]).argmin(1)  # noqa: E731  (state index)
            true, est = near(yte[:, j]), near(pred[:, j])
            maj = int(np.argmax([(ytr[:, j] == lv).sum() for lv in levels]))
            act[t] = {"levels": len(levels), "accuracy": float((true == est).mean()),
                      "balanced_accuracy": float(balanced_accuracy_score(true, est)),
                      "majority_accuracy": float((true == maj).mean())}
        out["zones"][z] = {
            "tags": tags,
            "stored_mlp_per_tag": stored[z]["100%"]["per_tag"],
            "stored_mlp_mean": zmean(np.array(list(stored[z]["100%"]["per_tag"].values()))),
            "mlp_mean": zmean(r_mlp), "hgb_mean": zmean(r_hgb), "temporal_mean": zmean(r_tmp),
            "mlp_per_tag": dict(zip(tags, map(float, r_mlp))), "hgb_per_tag": dict(zip(tags, map(float, r_hgb))),
            "temporal_per_tag": dict(zip(tags, map(float, r_tmp))), "actuators": act}
        log(f"{z}: MLP {zmean(r_mlp):.2f} (stored {out['zones'][z]['stored_mlp_mean']:.2f}), HGB {zmean(r_hgb):.2f}, "
            f"temporal {zmean(r_tmp):.2f}, actuators " + ", ".join(f"{t} {a['balanced_accuracy']:.2f}" for t, a in act.items()), t0)
    (RES / f"leakage_ext_seed{seed}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def summary() -> None:
    R = {s: json.loads((RES / f"leakage_ext_seed{s}.json").read_text(encoding="utf-8")) for s in SEEDS}
    names = list(R[SEEDS[0]]["zones"])
    L = ["# Leakage extensions (DESIGN 16.C), zone mean of per-tag R^2 clipped at 0, mean over 5 seeds [min, max]", "",
         "| zone | MLP (D10, stored) | MLP (rerun) | gradient boosting | temporal MLP (5 windows) |", "|---|---|---|---|---|"]
    out = {"zones": {}, "per_tag": {}, "actuators": {}}

    def f(z, k):
        x = [R[s]["zones"][z][k] for s in SEEDS]
        return f"{np.mean(x):.2f} [{min(x):.2f}, {max(x):.2f}]", float(np.mean(x))

    for z in names:
        cells = [f(z, k) for k in ("stored_mlp_mean", "mlp_mean", "hgb_mean", "temporal_mean")]
        out["zones"][z] = dict(zip(("stored_mlp", "mlp", "hgb", "temporal"), (c[1] for c in cells)))
        L.append(f"| {z} | " + " | ".join(c[0] for c in cells) + " |")
    L += ["", "## Per-tag R^2 (MLP, stored D10 attacker, mean over seeds; not clipped)", "", "| zone | tag | R^2 |", "|---|---|---|"]
    for z in names:
        for t in R[SEEDS[0]]["zones"][z]["tags"]:
            r = float(np.mean([R[s]["zones"][z]["stored_mlp_per_tag"][t] for s in SEEDS]))
            out["per_tag"][t] = r
            L.append(f"| {z} | {t} | {r:.2f} |")
    L += ["", "## Actuator states from the MLP prediction (mean over seeds)", "",
          "| zone | actuator | states | accuracy | balanced accuracy | majority-class accuracy |", "|---|---|---|---|---|---|"]
    for z in names:
        for t in R[SEEDS[0]]["zones"][z]["actuators"]:
            a = [R[s]["zones"][z]["actuators"].get(t) for s in SEEDS]
            a = [x for x in a if x]
            m = {k: float(np.mean([x[k] for x in a])) for k in ("accuracy", "balanced_accuracy", "majority_accuracy")}
            out["actuators"][t] = m
            L.append(f"| {z} | {t} | {a[0]['levels']} | {m['accuracy']:.3f} | {m['balanced_accuracy']:.3f} | {m['majority_accuracy']:.3f} |")
    (RES / "leakage_ext_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (RES / "leakage_ext_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    summary() if a.summary else run(a.seed)
