"""eTaPR (Hwang et al., SAC 2022) for every variant at the stored operating points (DESIGN.md 13.1).

Saved models, no retraining, no tuning: the multiplier per variant / seed / FA/h point is read from
results/{baselines,vertical}_seed<s>.json (at_<x>.m). eTaPR follows the authors' reference code
(wshw4ng/eTaPR, eTaPR_pkg/etapr.py) with theta_p = 0.5, theta_r = 0.1, delta = 0.

Usage:  python scripts/26_etapr.py --seed 42       # -> results/etapr_seed42.json
        python scripts/26_etapr.py --summary       # -> results/etapr_summary.{md,json}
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

from gradrl.data import build_dataset  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import K1Detector, persistent_alarms  # noqa: E402

from zfl.baselines import k1_inputs, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, vertical_scores  # noqa: E402

THETA_P, THETA_R, DELTA = 0.5, 0.1, 0.0
SEEDS = (42, 43, 44, 45, 46)
POINTS = ("at_0.5", "at_1.0", "at_2.0")
VARIANTS = ("B0", "B1", "B2", "M", "M+inv", "M-frozen")
RES = ZFL_ROOT / "results"


def etapr(A: np.ndarray, P: np.ndarray) -> dict:
    """A, P: (n, 2) inclusive integer ranges, A sorted and disjoint. delta = 0 (no ambiguous part)."""
    if len(A) == 0 or len(P) == 0:
        return {k: 0.0 for k in ("eTaR", "eTaRd", "eTaRp", "eTaP", "eTaPd", "eTaPp", "eTaF1")} | {"nP": int(len(P))}
    maxA = (A[:, 1] - A[:, 0] + 1).astype(float)
    maxP = (P[:, 1] - P[:, 0] + 1).astype(float)
    w = np.sqrt(maxP)
    W = w.sum()
    M = np.maximum(0, np.minimum(A[:, 1:2], P[None, :, 1]) - np.maximum(A[:, 0:1], P[None, :, 0]) + 1).astype(float)
    while True:                                   # pruning, as in the reference code
        r = M.sum(1) / maxA
        ka = np.flatnonzero((r < THETA_R) & (r != 0))
        M[ka, :] = 0
        c = M.sum(0) / maxP
        kp = np.flatnonzero((c < THETA_P) & (c != 0))
        M[:, kp] = 0
        if not len(ka) and not len(kp):
            break
    r, c = M.sum(1) / maxA, M.sum(0) / maxP
    d, k = (r >= THETA_R).astype(float), (c >= THETA_P).astype(float)
    pA = np.minimum(r, 1.0)
    eTaR = float((d * (1 + pA)).mean() / 2)
    eTaP = float((w * k * (1 + c)).sum() / (2 * W))
    return {"eTaR": eTaR, "eTaRd": float(d.mean()), "eTaRp": float(pA.mean()),
            "eTaP": eTaP, "eTaPd": float((w * k).sum() / W), "eTaPp": float((w * c).sum() / W),
            "eTaF1": 0.0 if eTaR + eTaP == 0 else 2 * eTaR * eTaP / (eTaR + eTaP),
            "nP": int(len(P)), "nP_incorrect": int((k == 0).sum())}


def runs(flag: np.ndarray, pos: np.ndarray, brk: np.ndarray) -> np.ndarray:
    """Inclusive ranges (in pos units) of True runs; a run also ends where brk[i] is True (i starts anew)."""
    f = flag.astype(int)
    start = (f == 1) & ((np.r_[0, f[:-1]] == 0) | brk)
    end = (f == 1) & ((np.r_[f[1:], 0] == 0) | np.r_[brk[1:], True])
    return np.c_[pos[start], pos[end]]


def run(seed: int) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    names = list(zone_tags)
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    local = []
    for d in inv.inv:
        tags = d.get("actuators", []) + [d[k] for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        local.append(len({zone_of_f[t] for t in tags}) == 1)
    local = np.array(local)
    flags = inv.evaluate(ds.X)[ds.end]
    pers = cfg["k1"]["persistence"]

    stored = {**json.loads((RES / f"baselines_seed{seed}.json").read_text(encoding="utf-8"))["variants"],
              **json.loads((RES / f"vertical_seed{seed}.json").read_text(encoding="utf-8"))["variants"]}
    scored = sorted(p["attack"] for p in stored["B0"]["per_attack"])
    # attack windows carry the K2 classifier split (train/val/test); detection scores all 36 attacks
    seq = ((ds.split == "test") & (ds.attack < 0)) | np.isin(ds.attack, scored)
    pos, ep, att = ds.end[seq], ds.episode[seq], ds.attack[seq]
    brk = np.r_[True, (np.diff(pos) != 1) | (ep[1:] != ep[:-1])]
    # anomaly ranges: contiguous windows of one attack id
    A = np.concatenate([runs(att == a, pos, brk) for a in scored])
    A = A[np.argsort(A[:, 0])]
    print(f"[{time.time() - t0:5.0f}s] seed {seed}: {seq.sum()} windows, {len(A)} anomaly ranges for {len(scored)} attacks",
          flush=True)

    art = ZFL_ROOT / "artifacts"
    res = {"seed": seed, "theta_p": THETA_P, "theta_r": THETA_R, "delta": DELTA, "n_anomaly_ranges": int(len(A)),
           "variants": {}}

    def score(name: str, ratio: np.ndarray, inv_flags: np.ndarray) -> None:
        inv_any = inv_flags.any(1) if inv_flags.shape[1] else np.zeros(len(ratio), bool)
        res["variants"][name] = {}
        for pt in POINTS:
            m = stored[name][pt]["m"]
            if m is None:
                res["variants"][name][pt] = None
                continue
            alarm = persistent_alarms(ratio > m, ds.episode, pers["k"], pers["n"]) | inv_any
            P = runs(alarm[seq], pos, brk)
            check = sum(bool(alarm[ds.attack == a].any()) for a in scored)
            assert check == stored[name][pt]["detected"], (name, pt, check, stored[name][pt]["detected"])
            res["variants"][name][pt] = {"m": m, "detected_stored": stored[name][pt]["detected"], **etapr(A, P)}
        r1 = res["variants"][name]["at_1.0"]
        print(f"[{time.time() - t0:5.0f}s] {name}: 1 FA/h eTaR {r1['eTaR']:.3f} eTaP {r1['eTaP']:.3f} "
              f"eTaF1 {r1['eTaF1']:.3f} (detected {r1['detected_stored']})", flush=True)

    b0 = K1Detector.load(art / "B0" / f"seed{seed}" / "central")
    R, _ = zone_ratios(ds, [("all", b0)])
    score("B0", R.max(1), flags)
    dets = [(z, K1Detector.load(art / "B1" / f"seed{seed}" / z)) for z in names]
    R, _ = zone_ratios(ds, dets)
    score("B1", R.max(1), flags[:, local])
    score("B2", R.max(1), flags)
    del R, dets
    for model in ("M", "M-frozen"):
        v = VerticalDetector.load(art / model / f"seed{seed}")
        R, _, _ = vertical_scores(ds, v)
        score(model, R.max(1), flags[:, local])
        if model == "M":
            score("M+inv", R.max(1), flags)
        del R, v
    (RES / f"etapr_seed{seed}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


DISP = {"B0": "Central", "B1": "Zone-Local", "B2": "Zone-Local+Inv", "M": "Split-Fusion",
        "M+inv": "Split-Fusion+Inv", "M-frozen": "Frozen-Fusion"}


def summary() -> None:
    R = {s: json.loads((RES / f"etapr_seed{s}.json").read_text(encoding="utf-8"))["variants"] for s in SEEDS}
    out = {"theta_p": THETA_P, "theta_r": THETA_R, "delta": DELTA, "table": {}, "paired": {}}
    L = ["# eTaPR (DESIGN 13.1, post-hoc, secondary), SWaT 2015, d = 8, seeds 42-46", "",
         f"theta_p = {THETA_P}, theta_r = {THETA_R}, delta = {DELTA}; operating points as stored (at_x.m).", ""]
    for pt in POINTS:
        L += [f"## {pt[3:]} FA/h", "", "| variant | code | eTaR | eTaP | eTaF1 | eTaF1 min-max | eTaR_d | eTaP_d | predictions |",
              "|---|---|---|---|---|---|---|---|---|"]
        for v in VARIANTS:
            rows = [R[s][v][pt] for s in SEEDS if R[s][v][pt]]
            g = {k: float(np.mean([r[k] for r in rows])) for k in ("eTaR", "eTaP", "eTaF1", "eTaRd", "eTaPd", "nP")}
            f1 = [r["eTaF1"] for r in rows]
            g |= {"eTaF1_min": min(f1), "eTaF1_max": max(f1), "n_seeds": len(rows)}
            out["table"].setdefault(pt, {})[v] = g
            L.append(f"| {DISP[v]} | {v} | {g['eTaR']:.3f} | {g['eTaP']:.3f} | {g['eTaF1']:.3f} | {min(f1):.3f}-{max(f1):.3f} "
                     f"| {g['eTaRd']:.3f} | {g['eTaPd']:.3f} | {g['nP']:.0f} |")
        L += ["", "| comparison (eTaF1) | per-seed diff | mean | seeds new > ref |", "|---|---|---|---|"]
        for new, ref in (("M", "B1"), ("M+inv", "B0"), ("M+inv", "B2"), ("M", "M-frozen")):
            dd = [R[s][new][pt]["eTaF1"] - R[s][ref][pt]["eTaF1"] for s in SEEDS if R[s][new][pt] and R[s][ref][pt]]
            out["paired"].setdefault(pt, {})[f"{new} vs {ref}"] = {"diffs": dd, "mean": float(np.mean(dd)),
                                                                   "n_pos": int(sum(x > 0 for x in dd))}
            L.append(f"| {DISP[new]} vs {DISP[ref]} | {', '.join(f'{x:+.3f}' for x in dd)} | {np.mean(dd):+.3f} | "
                     f"{sum(x > 0 for x in dd)}/{len(dd)} |")
        L.append("")
    (RES / "etapr_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (RES / "etapr_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    summary() if a.summary else run(a.seed)
