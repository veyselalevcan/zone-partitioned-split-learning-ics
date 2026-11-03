"""GRAD-RL chain on M+inv vs on B0 (DESIGN.md D7, RQ7).

  paired     per-attack detection / appropriate response, McNemar exact
  normal     false incidents per day by calendar day (attack-period normal)
  ks         D7 check: two-sample KS on PPO inputs (risk, K2 confidence, hazard) on train-split
             rows where the chain is in an incident (status != NORMAL)
  matched    K1 multiplier m for M such that its raw K1 exceedance onsets (ratio > m, before
             persistence) on attack-period normal equal B0's (ratio > 1); evaluation convention of the
             operating curve, DESIGN 5.5

Usage:  python scripts/07_chain_compare.py --seed 42
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, ks_2samp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

B0_LIVE = ZFL_ROOT.parent / "GRAD-RL" / "results" / "swat"
EXCL = ["grace", "recal", "excluded"]


def mcnemar(a, b) -> dict:
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    ro, no = int((a & ~b).sum()), int((~a & b).sum())
    return {"ref_only": ro, "new_only": no, "p": float(binomtest(ro, ro + no).pvalue) if ro + no else 1.0}


def onsets(alarm: pd.Series, nm: pd.Series) -> int:
    return int(((alarm.astype(int).diff() == 1) & nm).sum())


def main(seed: int) -> None:
    am = json.loads((ZFL_ROOT / "results" / f"live_analysis_M_seed{seed}.json").read_text())
    ab = json.loads((B0_LIVE / "live_analysis_B0_rerun.json").read_text())
    pm = pd.DataFrame(am["per_attack"]).set_index("attack")
    pb = pd.DataFrame(ab["per_attack"]).set_index("attack").loc[pm.index]
    out = {"paired": {}}
    for k in ("detected", "appropriate_response"):
        out["paired"][k] = mcnemar(pb[k].fillna(False), pm[k].fillna(False))
        out["paired"][k]["lost"] = [int(i) for i in pm.index[pb[k].fillna(False) & ~pm[k].fillna(False)]]
        out["paired"][k]["gained"] = [int(i) for i in pm.index[~pb[k].fillna(False) & pm[k].fillna(False)]]
    both = pm["detected"].fillna(False) & pb["detected"].fillna(False)
    d = (pm.loc[both, "delay_s"] - pb.loc[both, "delay_s"]).astype(float)
    out["paired"]["delay_s_diff_median"] = float(d.median())
    out["paired"]["delay_s_m_faster"] = int((d < 0).sum())
    out["paired"]["delay_s_b0_faster"] = int((d > 0).sum())

    cols = ["t", "attack", "cls", "split", "status", "k1_alarm", "k1_ratio", "invariants", "confidence", "risk", "hazard", "action"]
    dm = pd.read_csv(ZFL_ROOT / "results" / f"chain_M_seed{seed}" / "live" / "decisions.csv", usecols=cols, low_memory=False)
    db = pd.read_csv(B0_LIVE / "live" / "decisions.csv", usecols=cols, low_memory=False)

    # normal operation by day
    by_day = {}
    for name, df in (("M+inv", dm), ("B0", db)):
        nm = (df["cls"] == "Normal") & ~df["split"].isin(EXCL)
        al = df["status"] != "NORMAL"
        day = pd.to_datetime(df["t"]).dt.date.astype(str)
        st = (al.astype(int).diff() == 1) & nm
        k1 = (df["k1_alarm"] == 1)
        by_day[name] = {"incidents": st.groupby(day).sum().astype(int).to_dict(),
                        "k1_alarm_share": (k1 & nm).groupby(day).sum().div(nm.groupby(day).sum()).round(4).to_dict(),
                        "invariant_share": (df["invariants"].notna() & nm).groupby(day).sum()
                                           .div(nm.groupby(day).sum()).round(4).to_dict()}
    out["normal_by_day"] = by_day

    # D7: PPO inputs on train-split incident rows
    out["ks"] = {}
    for c in ("risk", "confidence", "hazard"):
        x = dm.loc[(dm["split"] == "train") & (dm["status"] != "NORMAL"), c].dropna()
        y = db.loc[(db["split"] == "train") & (db["status"] != "NORMAL"), c].dropna()
        r = ks_2samp(x, y)
        out["ks"][c] = {"D": float(r.statistic), "p": float(r.pvalue), "n_M": len(x), "n_B0": len(y),
                        "median_M": float(x.median()), "median_B0": float(y.median())}

    # matched K1 operating point (K1 only, invariants ignored)
    nm_m = (dm["cls"] == "Normal") & ~dm["split"].isin(EXCL)
    nm_b = (db["cls"] == "Normal") & ~db["split"].isin(EXCL)
    target = onsets(db["k1_ratio"] > 1.0, nm_b)
    grid = np.round(np.arange(1.0, 4.01, 0.05), 2)
    on = [onsets(dm["k1_ratio"] > m, nm_m) for m in grid]
    m_star = float(next((m for m, o in zip(grid, on) if o <= target), grid[-1]))
    ev_b = (db["k1_ratio"] > 1.0) | db["invariants"].notna()
    det_b = ev_b[db["attack"] >= 0].groupby(db["attack"][db["attack"] >= 0]).any()
    am_ = dm["attack"] >= 0
    det_m = ((dm["k1_ratio"] > m_star) | dm["invariants"].notna())[am_].groupby(dm["attack"][am_]).any()
    out["matched"] = {"b0_k1_onsets": target, "m_onsets_at_1": on[0], "m_star": m_star,
                      "offline_evidence_detected": {"B0": int(det_b.sum()), "M+inv": int(det_m.sum()),
                                                    "lost": [int(i) for i in det_b.index[det_b & ~det_m]],
                                                    "gained": [int(i) for i in det_b.index[~det_b & det_m]]},
                      "curve": {f"{m:.2f}": o for m, o in zip(grid, on)}}

    path = ZFL_ROOT / "results" / f"chain_compare_seed{seed}.json"
    path.write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != "matched"} | {"matched": {k: v for k, v in out["matched"].items() if k != "curve"}}, indent=1, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    main(ap.parse_args().seed)
