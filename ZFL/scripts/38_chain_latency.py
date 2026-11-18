"""Response-chain latency breakdown (DESIGN.md 16.E), stored decision logs only, descriptive.

Per detected attack, seconds relative to the labelled attack start: incident start (an alarm already
running up to 300 s before the label belongs to the attack), first detector alarm inside the attack, first
operator alert, first response (disruptive or sensor verification; the GRAD-RL response-delay definition),
first autonomous disruptive action and first human-gate request (search until 300 s after the attack).
Medians over detected attacks; for M+inv the per-seed medians are averaged. Also the per-decision
processing time (latency_ms) on the development machine.

Usage:  python scripts/38_chain_latency.py   -> results/chain_latency.{md,json}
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
RUNS = {42: "chain_M_seed42_m1.7", 43: "chain_M_seed43_m2.45", 44: "chain_M_seed44_m1.75",
        45: "chain_M_seed45_m2.25", 46: "chain_M_seed46_m2.25"}
TAIL, PRE = 300, 300
DISRUPTIVE = {"BLOCK_SOURCE", "RESTORE_PLC_STATE", "ISOLATE_PLC_NETWORK", "EMERGENCY_SHUTDOWN"}
COLS = ["attack", "cls", "status", "action", "mode", "latency_ms"]
STEPS = ("incident_start", "alarm", "alert", "response", "autonomous", "human_gate")


def per_attack(path: Path) -> tuple[dict, dict]:
    """Definitions of GRAD-RL scripts/07_live_analysis.py (tail 300 s, incident may start up to 300 s before
    the labelled start): detection inside the attack; responses counted from the incident start, so they
    can be negative (seconds relative to the labelled start). Only detected attacks are kept."""
    d = pd.read_csv(path, usecols=COLS, low_memory=False)
    alarm = (d["status"] != "NORMAL").to_numpy()
    act = d["action"].to_numpy()
    mode = d["mode"].to_numpy()
    ev = {"response": np.isin(act, list(DISRUPTIVE | {"VERIFY_SENSORS", "VERIFY_HMI"})),
          "alert": act == "ALERT_OPERATOR",
          "autonomous": (mode == "AUTONOMOUS") & np.isin(act, list(DISRUPTIVE)),
          "human_gate": mode == "HUMAN_APPROVAL"}
    out = {}
    for a, g in d[d["attack"] >= 0].groupby("attack"):
        if g["cls"].iloc[0] == "UNMATCHED":
            continue
        lo, hi = g.index[0], g.index[-1]
        det = np.flatnonzero(alarm[lo:hi + 1])
        if not len(det):
            continue
        lo_inc = lo
        while lo_inc > max(0, lo - PRE) and alarm[lo_inc] and alarm[lo_inc - 1]:
            lo_inc -= 1
        r = {"alarm": float(det[0]), "incident_start": float(lo_inc - lo)}
        for k, e in ev.items():
            hit = np.flatnonzero(e[lo_inc:min(hi + TAIL, len(d) - 1) + 1])
            r[k] = float(hit[0] + lo_inc - lo) if len(hit) else None   # rows are 1 s apart
        out[int(a)] = r
    lat = d["latency_ms"].to_numpy(float)
    return out, {"p50": float(np.nanmedian(lat)), "p99": float(np.nanpercentile(lat, 99))}


def summarise(pa: dict) -> dict:
    s = {}
    for k in STEPS:
        v = [r[k] for r in pa.values() if r[k] is not None]
        s[k] = {"n": len(v), "median_s": float(np.median(v)) if v else None}
    # step-to-step: incident start -> first response, among detected attacks with a response
    gaps = [r["response"] - r["incident_start"] for r in pa.values() if r["response"] is not None]
    s["incident_to_response"] = {"n": len(gaps), "median_s": float(np.median(gaps)) if gaps else None}
    return s


def main() -> None:
    folder = json.loads((RES / "chain_actions.json").read_text(encoding="utf-8"))["B0"]["folder"]
    b0, b0lat = per_attack(B0_DIR / folder / "decisions.csv")
    res = {"design": "16.E", "B0": {"folder": folder, "summary": summarise(b0), "processing_ms": b0lat, "per_attack": b0},
           "M+inv": {}}
    for s, r in RUNS.items():
        pa, lat = per_attack(RES / r / "live" / "decisions.csv")
        res["M+inv"][str(s)] = {"run": r, "summary": summarise(pa), "processing_ms": lat, "per_attack": pa}
    keys = STEPS + ("incident_to_response",)
    L = ["# Response-chain latency breakdown (DESIGN 16.E; descriptive)", "",
         "Seconds relative to the labelled attack start, detected attacks only (median; negative: the incident began before the label). Central: GRAD-RL v2.1 "
         f"chain (`{folder}`); Split-Fusion+Inv: matched operating point m*, mean of the per-seed medians (range).", "",
         "| step | Central (n) | Split-Fusion+Inv (n, mean over seeds) |", "|---|---|---|"]
    for k in keys:
        b = res["B0"]["summary"][k]
        m = [res["M+inv"][str(s)]["summary"][k] for s in RUNS]
        mv = [x["median_s"] for x in m if x["median_s"] is not None]
        L.append(f"| {k.replace('_', ' ')} | {b['median_s'] if b['median_s'] is not None else '-'} ({b['n']}) | "
                 + (f"{np.mean(mv):.1f} [{min(mv):.0f}, {max(mv):.0f}] ({np.mean([x['n'] for x in m]):.1f})" if mv else "-")
                 + " |")
    pl = [res["M+inv"][str(s)]["processing_ms"] for s in RUNS]
    L += ["", f"Processing time per decision (development machine, includes explanation): Central p50 "
          f"{b0lat['p50']:.1f} ms, p99 {b0lat['p99']:.1f} ms; Split-Fusion+Inv p50 {np.mean([x['p50'] for x in pl]):.1f} ms, "
          f"p99 {np.mean([x['p99'] for x in pl]):.1f} ms (mean over seeds)."]
    (RES / "chain_latency.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (RES / "chain_latency.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
