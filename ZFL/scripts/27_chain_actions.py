"""Chain action breakdown by type (DESIGN.md 13.2): what the GRAD-RL chain does, per day of normal
operation and inside attack windows, for M+inv at m* (5 seeds) and for B0 v2.1.

Reads saved decisions.csv files only; trains and runs nothing.
Usage:  python scripts/27_chain_actions.py   -> results/chain_actions.{md,json}
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

RES = ZFL_ROOT / "results"
B0_DIR = ZFL_ROOT.parent.parent / "FL-WGAN-GP-GRAD-RL" / "GRAD-RL" / "results" / "swat"
B0_JSON = B0_DIR / "live_analysis_v2.1.json"
RUNS = {42: "chain_M_seed42_m1.7", 43: "chain_M_seed43_m2.45", 44: "chain_M_seed44_m1.75",
        45: "chain_M_seed45_m2.25", 46: "chain_M_seed46_m2.25"}
DISRUPTIVE = {"BLOCK_SOURCE", "RESTORE_PLC_STATE", "ISOLATE_PLC_NETWORK", "EMERGENCY_SHUTDOWN"}
TAIL = 300
COLS = ["cls", "split", "status", "attack", "action", "mode"]


def breakdown(path: Path) -> dict:
    d = pd.read_csv(path, usecols=COLS, low_memory=False)
    nm = (d["cls"] == "Normal") & (~d["split"].isin(["grace", "recal", "excluded"]))
    days = nm.sum() / 86400
    alarm = d["status"] != "NORMAL"
    on = (alarm & nm).astype(int)
    onsets = int(((on.diff() == 1) & nm).sum())
    dn = d[nm & (d["action"] != "MONITOR")]
    by = dn.groupby(["action", "mode"]).size()
    normal = {"days": float(days), "false_incidents_per_day": onsets / days,
              "disruptive_per_day": float(dn["action"].isin(DISRUPTIVE).sum() / days),
              "per_day": {f"{a}|{m}": float(n / days) for (a, m), n in by.items()}}
    # attack windows (+ tail), scored attacks only
    att = np.zeros(len(d), bool)
    for a, g in d[d["attack"] >= 0].groupby("attack"):
        if g["cls"].iloc[0] == "UNMATCHED":
            continue
        att[g.index[0]: min(g.index[-1] + TAIL, len(d) - 1) + 1] = True
    da = d[att & (d["action"] != "MONITOR")]
    attack = {f"{a}|{m}": int(n) for (a, m), n in da.groupby(["action", "mode"]).size().items()}
    return {"normal": normal, "attack_windows": attack}


def main() -> None:
    out = {"seeds": {}}
    # B0: pick the decisions folder whose normal-operation numbers equal live_analysis_v2.1.json
    ref = json.loads(B0_JSON.read_text(encoding="utf-8"))["normal_operation"]
    for sub in ("live", "live_v2.1a", "live_v2.0"):
        b = breakdown(B0_DIR / sub / "decisions.csv")
        if abs(b["normal"]["disruptive_per_day"] - ref["disruptive_actions_per_day"]) < 1e-6 and \
                abs(b["normal"]["false_incidents_per_day"] - ref["false_incidents_per_day"]) < 1e-6:
            out["B0"] = {"folder": sub, **b}
            break
    assert "B0" in out, "no B0 decisions folder matches live_analysis_v2.1.json"
    for s, r in RUNS.items():
        out["seeds"][str(s)] = breakdown(RES / r / "live" / "decisions.csv")
        lj = json.loads((RES / f"live_analysis_M_seed{s}_m{r.split('_m')[1]}.json").read_text(encoding="utf-8"))
        assert abs(out["seeds"][str(s)]["normal"]["disruptive_per_day"]
                   - lj["normal_operation"]["disruptive_actions_per_day"]) < 1e-6

    keys = sorted(set(out["B0"]["normal"]["per_day"]) | {k for v in out["seeds"].values() for k in v["normal"]["per_day"]})
    agg = {}
    for k in keys:
        v = np.array([out["seeds"][str(s)]["normal"]["per_day"].get(k, 0.0) for s in RUNS])
        agg[k] = {"B0": out["B0"]["normal"]["per_day"].get(k, 0.0), "mean": float(v.mean()),
                  "min": float(v.min()), "max": float(v.max())}
    out["normal_per_day_aggregate"] = agg
    akeys = sorted(set(out["B0"]["attack_windows"]) | {k for v in out["seeds"].values() for k in v["attack_windows"]})
    out["attack_windows_aggregate"] = {
        k: {"B0": out["B0"]["attack_windows"].get(k, 0),
            "mean": float(np.mean([out["seeds"][str(s)]["attack_windows"].get(k, 0) for s in RUNS]))} for k in akeys}
    (RES / "chain_actions.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    L = ["# Chain actions by type (DESIGN 13.2)", "",
         f"B0 v2.1 decisions: `{out['B0']['folder']}`; Split-Fusion+Inv (M+inv) at m*, seeds 42-46, v2.1 policy.",
         "Normal operation as in GRAD-RL 07_live_analysis.py. Disruptive = " + ", ".join(sorted(DISRUPTIVE)) + ".", "",
         "## Per day of normal operation", "", "| action | mode | B0 | M+inv mean | M+inv min-max |", "|---|---|---|---|---|"]
    for k in keys:
        a, m = k.split("|")
        g = agg[k]
        L.append(f"| {a}{' *' if a in DISRUPTIVE else ''} | {m} | {g['B0']:.1f} | {g['mean']:.1f} | {g['min']:.1f}-{g['max']:.1f} |")
    fi = [out["seeds"][str(s)]["normal"]["false_incidents_per_day"] for s in RUNS]
    dp = [out["seeds"][str(s)]["normal"]["disruptive_per_day"] for s in RUNS]
    L += ["", f"False incidents / day: B0 {out['B0']['normal']['false_incidents_per_day']:.1f}, M+inv {np.mean(fi):.1f} "
          f"({min(fi):.1f}-{max(fi):.1f}). Disruptive / day: B0 {out['B0']['normal']['disruptive_per_day']:.1f}, "
          f"M+inv {np.mean(dp):.1f} ({min(dp):.1f}-{max(dp):.1f}). (* = disruptive)", "",
          "## Inside attack windows (+300 s), total over the 36 attacks", "", "| action | mode | B0 | M+inv mean |", "|---|---|---|---|"]
    for k in akeys:
        a, m = k.split("|")
        g = out["attack_windows_aggregate"][k]
        L.append(f"| {a}{' *' if a in DISRUPTIVE else ''} | {m} | {g['B0']} | {g['mean']:.1f} |")
    (RES / "chain_actions.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
