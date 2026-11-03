"""Ablation study and statistical significance for every GRAD-RL layer.

Unit of analysis = attack (paired across variants). Tests:
  detection      K1 only vs K1 + invariants        McNemar exact; vs chance alarms (Poisson-binomial)
  localisation   K1 culprit vs invariant-located   McNemar exact; vs random stage (binomial)
  technique      global K2 vs K2-local (both LOAO)  McNemar exact; vs majority class (binomial)
  risk (K3)      full / no-graph / no-topology / anomaly-only: AUC for attacks that really
                 changed the plant (official "Actual Change") with paired bootstrap CIs
  response (K4)  PPO+shield vs playbook / random / PPO without shield: paired Wilcoxon on
                 per-episode return (identical seeds) + bootstrap CI of the mean difference
All proportions get 95 % bootstrap CIs (10 000 resamples over attacks / episodes).

Usage:  python scripts/06_statistics.py --config swat
"""

import argparse
import json
import sys
from math import comb
from pathlib import Path

import numpy as np
import xgboost as xgb
from scipy.stats import binomtest, spearmanr, wilcoxon
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gradrl.config import load_config
from gradrl.data import NORMAL, build_dataset, load_scaler, load_swat_attacks
from gradrl.k1_detector import K1Detector, persistent_alarms
from gradrl.k2_classifier import K2Classifier
from gradrl.k3_graph import RiskEngine, Topology

RNG = np.random.default_rng(0)
B = 10000


def ci(x) -> list:
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return [None, None]
    m = RNG.integers(0, len(x), (B, len(x)))
    return [float(np.quantile(x[m].mean(1), 0.025)), float(np.quantile(x[m].mean(1), 0.975))]


def prop(x) -> dict:
    x = np.asarray(x, dtype=float)
    return {"value": float(x.mean()) if len(x) else None, "ci95": ci(x), "n": int(len(x))}


def mcnemar(a, b) -> dict:
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    n01, n10 = int((~a & b).sum()), int((a & ~b).sum())
    p = binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
    return {"baseline_only": n10, "variant_only": n01, "p_value": float(p)}


def poisson_binomial_sf(p: np.ndarray, k: int) -> float:
    """P(X >= k) for a sum of independent Bernoulli(p_i)."""
    dist = np.zeros(len(p) + 1)
    dist[0] = 1.0
    for pi in p:
        dist[1:] = dist[1:] * (1 - pi) + dist[:-1] * pi
        dist[0] *= 1 - pi
    return float(dist[k:].sum())


def xgb_fit(X, y, classes):
    yi = np.array([classes.index(v) for v in y])
    m = xgb.XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.9, colsample_bytree=0.9,
                          objective="multi:softprob", num_class=len(classes), random_state=0, n_jobs=4)
    w = np.bincount(yi, minlength=len(classes)).astype(float)
    m.fit(X, yi, sample_weight=(len(yi) / (len(classes) * np.maximum(w, 1)))[yi])
    return m


def k4_tests(cfg, out: dict) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import importlib
    from stable_baselines3 import PPO
    from gradrl.k4_agent import PlaybookPolicy, PPOPolicy, RandomPolicy, evaluate
    m = importlib.import_module("03_train_k4")
    env = m.build_env(cfg, cfg["k4"]["eval_splits"], cfg["k4"]["seed"] + 1)
    model = PPO.load(cfg.artifacts_dir / "k4_ppo.zip", device="cpu")

    class Unshielded(PPOPolicy):
        name = "PPO without rule shield"
        shield = False

        def act(self, obs, env):
            import torch
            with torch.no_grad():
                p = self.model.policy.get_distribution(torch.as_tensor(obs[None])).distribution.probs[0].numpy()
            return int(p.argmax())

    res = {}
    for p in [PPOPolicy(model), PlaybookPolicy(), RandomPolicy(), Unshielded(model)]:
        res[p.name] = evaluate(p, env, repeats=20, fa_episodes=100)
    base = np.array([e["return"] for e in res["PPO + rule shield (GRAD-RL)"]["episodes"]])
    is_att = np.array([e["scenario"] != "FALSE_ALARM" for e in res["PPO + rule shield (GRAD-RL)"]["episodes"]])
    k4 = {"summary": {k: v["summary"] for k, v in res.items()}, "paired_vs_ppo": {}}
    for name, r in res.items():
        if name.startswith("PPO + rule"):
            continue
        other = np.array([e["return"] for e in r["episodes"]])
        for part, msk in (("all", np.ones_like(is_att)), ("attacks", is_att), ("false_alarms", ~is_att)):
            d = base[msk] - other[msk]
            p = float(wilcoxon(d).pvalue) if np.any(d != 0) else 1.0
            k4["paired_vs_ppo"].setdefault(name, {})[part] = {
                "mean_diff_ppo_minus_other": float(d.mean()), "ci95": ci(d), "wilcoxon_p": p, "n": int(msk.sum())}
    out["k4"] = k4


def main(config: str, skip_k4: bool) -> None:
    cfg = load_config(config)
    art, res = cfg.artifacts_dir, cfg.results_dir
    out: dict = {"dataset": cfg.name}
    if not skip_k4:
        k4_tests(cfg, out)
    if cfg["dataset"]["type"] != "swat":
        (res / "statistics.json").write_text(json.dumps(out, indent=2))
        print(json.dumps(out, indent=1)[:4000])
        return

    from gradrl.invariants import InvariantSet
    from gradrl.k2_local import K2Local
    ds = build_dataset(cfg, scaler=load_scaler(art / "scaler.joblib"))
    k1, k2 = K1Detector.load(art), K2Classifier.load(art)
    topo = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml")
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features).load_params(art / "invariants.json")
    kl = K2Local(ds.features, topo.feature_asset, cfg["k2"]["actuator_regex"], inv.meta, cfg["k2"]).load(art)
    feats, n = ds.features, len(ds.end)
    feat_asset = np.array([topo.feature_asset.get(f, "?") for f in feats])
    attacks = {a["id"]: a for a in load_swat_attacks(cfg)}

    ratio = np.zeros(n, np.float32)
    top1 = np.zeros(n, np.int16)
    for idx, w in ds.chunks(np.arange(n)):
        s, c = k1.score(w)
        ratio[idx], top1[idx] = s / k1.threshold, c.argmax(1)
    p = cfg["k1"]["persistence"]
    k1_alarm = persistent_alarms(ratio > 1, ds.episode, p["k"], p["n"])
    flags = inv.evaluate(ds.X)[ds.end]
    full_alarm = k1_alarm | flags.any(1)

    # ---------------------------------------------------------------- detection
    nt = ds.mask("test", normal=True)
    hours = nt.sum() / 3600
    rows = []
    for e in np.unique(ds.episode[(ds.cls != NORMAL) & (ds.cls != "UNMATCHED")]):
        m = ds.episode == e
        aid = int(ds.attack[m][0])
        rows.append({"attack": aid, "cls": str(ds.cls[m][0]), "split": str(ds.split[m][0]), "windows": int(m.sum()),
                     "det_k1": bool(k1_alarm[m].any()), "det_full": bool(full_alarm[m].any()),
                     "actual_change": bool(attacks[aid]["actual_change"])})
    det = {}
    for name, al in (("k1_only", k1_alarm), ("k1_plus_invariants", full_alarm)):
        rate = np.sum(np.diff(np.r_[0, al[nt].astype(int)]) == 1) / hours          # false-alarm onsets / h
        pchance = np.array([1 - np.exp(-rate * r["windows"] / 3600) for r in rows])
        k = sum(r["det_full" if name != "k1_only" else "det_k1"] for r in rows)
        det[name] = {"detected": prop([r["det_full" if name != "k1_only" else "det_k1"] for r in rows]),
                     "false_alarm_onsets_per_hour": float(rate), "window_fpr": float(al[nt].mean()),
                     "expected_by_chance": float(pchance.sum()), "p_vs_chance": poisson_binomial_sf(pchance, k)}
    det["mcnemar_invariants"] = mcnemar([r["det_k1"] for r in rows], [r["det_full"] for r in rows])
    out["detection"] = det

    # ---------------------------------------------------------------- localisation
    process_assets = [a for a, d in topo.assets.items() if d.get("level") == "L0" and d.get("features")]
    ev = np.load(art / "evidence.npz", allow_pickle=True)
    loc_rows = []
    for r in rows:
        m = (ds.attack == r["attack"]) & full_alarm
        exp_assets = {topo.feature_asset[t] for t in attacks[r["attack"]]["points"] if t in topo.feature_asset}
        if not m.sum() or not exp_assets:
            continue
        v1, c1 = np.unique(feat_asset[top1[m]], return_counts=True)
        v2, c2 = np.unique(ev["culprit_asset"][m], return_counts=True)
        loc_rows.append({"attack": r["attack"], "k1": v1[c1.argmax()] in exp_assets, "full": v2[c2.argmax()] in exp_assets,
                         "p0": len(exp_assets & set(process_assets)) / len(process_assets)})
    k_full = sum(x["full"] for x in loc_rows)
    p0 = np.array([x["p0"] for x in loc_rows])
    out["localisation"] = {"k1_culprit": prop([x["k1"] for x in loc_rows]), "invariant_located": prop([x["full"] for x in loc_rows]),
                           "chance_mean": float(p0.mean()), "p_vs_chance": poisson_binomial_sf(p0, k_full),
                           "mcnemar": mcnemar([x["k1"] for x in loc_rows], [x["full"] for x in loc_rows])}

    # ---------------------------------------------------------------- technique (LOAO, same protocol for both)
    sel = np.flatnonzero(full_alarm & np.isin(ds.cls, kl.classes))
    GF = np.zeros((len(sel), len(k2.feature_names)), np.float32)
    LF = np.zeros((len(sel), 13), np.float32)
    for j0 in range(0, len(sel), 20000):
        idx = sel[j0:j0 + 20000]
        w = ds.windows(idx)
        s, c = k1.score(w)
        GF[j0:j0 + len(idx)] = k2.featurize(w)
        LF[j0:j0 + len(idx)], _ = kl.featurize(c, s / k1.threshold, flags[idx], ds.X[ds.end[idx]], w)
    ep = ds.episode[sel]
    y = ds.cls[sel]
    classes = sorted(set(y))
    tech_rows = []
    for e in np.unique(ep):
        tr = np.concatenate([np.flatnonzero(ep == o)[:400] for o in np.unique(ep) if o != e])
        te = ep == e
        if len(set(y[tr])) < 2:
            continue
        res_ = {}
        for name, F in (("global", GF), ("local", LF)):
            m_ = xgb_fit(F[tr], y[tr], classes)
            pr = np.asarray(classes)[m_.predict_proba(F[te]).argmax(1)]
            v, c = np.unique(pr, return_counts=True)
            res_[name] = v[c.argmax()] == y[te][0]
        tech_rows.append({"attack": int(ds.attack[sel][te][0]), "true": str(y[te][0]), **res_})
    true = [t["true"] for t in tech_rows]
    maj = max(set(true), key=true.count)
    p_maj = true.count(maj) / len(true)
    kloc = sum(t["local"] for t in tech_rows)
    out["technique"] = {"global_k2": prop([t["global"] for t in tech_rows]), "k2_local": prop([t["local"] for t in tech_rows]),
                        "majority_class": maj, "majority_rate": p_maj,
                        "p_local_vs_majority": float(binomtest(kloc, len(tech_rows), p_maj, alternative="greater").pvalue),
                        "p_local_vs_uniform": float(binomtest(kloc, len(tech_rows), 1 / len(classes), alternative="greater").pvalue),
                        "mcnemar": mcnemar([t["global"] for t in tech_rows], [t["local"] for t in tech_rows]),
                        "per_attack": tech_rows}

    # ---------------------------------------------------------------- K3 risk ablation
    kd = cfg.resolve(cfg["k3"]["knowledge_dir"])
    variants = {"full": RiskEngine(kd, cfg["k3"]),
                "no_graph": RiskEngine(kd, {**cfg["k3"], "cascade_gamma": 0.0}),
                "no_topology": RiskEngine(kd, cfg["k3"])}
    variants["no_graph"].topology.betweenness = {k: 0.0 for k in variants["no_graph"].topology.betweenness}
    cls_ev = [str(c) for c in ev["classes"]]
    risk_rows = []
    for r in rows:
        m = np.flatnonzero((ds.attack == r["attack"]) & ev["alarm"])
        if not len(m):
            continue
        m = m[:: max(1, len(m) // 60)]
        rr = {}
        for name, eng in variants.items():
            vals = []
            for i in m:
                probs = dict(zip(cls_ev, ev["probs"][i].tolist()))
                target = None if name == "no_topology" else str(ev["culprit_asset"][i])
                vals.append(eng.risk(probs, True, float(ev["ratio"][i]), target).risk)
            rr[name] = float(np.mean(vals))
        a_bar = np.minimum(1, np.log1p(np.maximum(0, ev["ratio"][m] - 1)) / np.log1p(cfg["k3"]["alpha_saturation"]))
        rr["anomaly_only"] = float(np.mean(10 * (1 + a_bar) / 2))
        risk_rows.append({"attack": r["attack"], "actual_change": r["actual_change"],
                          "max_hazard": float(ev["hazard"][ds.attack == r["attack"]].max()), **rr})
    yac = np.array([x["actual_change"] for x in risk_rows])
    hz = np.array([x["max_hazard"] for x in risk_rows])
    k3 = {"attacks": len(risk_rows), "actual_change_attacks": int(yac.sum())}
    idx_b = RNG.integers(0, len(risk_rows), (2000, len(risk_rows)))
    for name in ("full", "no_graph", "no_topology", "anomaly_only"):
        s = np.array([x[name] for x in risk_rows])
        aucs = [roc_auc_score(yac[b], s[b]) for b in idx_b if 0 < yac[b].sum() < len(b)]
        k3[name] = {"auc_actual_change": float(roc_auc_score(yac, s)), "auc_ci95": [float(np.quantile(aucs, .025)), float(np.quantile(aucs, .975))],
                    "spearman_vs_max_hazard": float(spearmanr(s, hz).statistic)}
    for name in ("no_graph", "no_topology", "anomaly_only"):
        s0, s1 = np.array([x["full"] for x in risk_rows]), np.array([x[name] for x in risk_rows])
        diffs = [roc_auc_score(yac[b], s0[b]) - roc_auc_score(yac[b], s1[b]) for b in idx_b if 0 < yac[b].sum() < len(b)]
        k3[f"auc_diff_full_minus_{name}"] = {"mean": float(np.mean(diffs)), "ci95": [float(np.quantile(diffs, .025)), float(np.quantile(diffs, .975))]}
    k3["per_attack"] = risk_rows
    out["k3_risk"] = k3

    (res / "statistics.json").write_text(json.dumps(out, indent=2, default=str))
    short = {k: v for k, v in out.items() if k not in ("technique", "k3_risk")}
    print(json.dumps(short, indent=1, default=str)[:6000])
    print(json.dumps({k: v for k, v in out["technique"].items() if k != "per_attack"}, indent=1))
    print(json.dumps({k: v for k, v in out["k3_risk"].items() if k != "per_attack"}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="swat")
    ap.add_argument("--skip-k4", action="store_true")
    a = ap.parse_args()
    main(a.config, a.skip_k4)
