"""Analyse the live test (scripts/05_live_test.py): how GRAD-RL behaved on every attack.

Per attack: detected, detection delay, technique and location correct, first response and
its delay, whether the response matched the technique (T0855/T0813/T0836 need control to be
restored; T0856 needs the source blocked or sensors verified), autonomous vs human-gated
decisions, peak risk. Normal operation: false incidents, disruptive actions and approval
requests per day (operator burden). 95 % bootstrap CIs over attacks.

Usage:  python scripts/07_live_analysis.py --config swat
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gradrl.config import load_config, load_yaml
from gradrl.data import NORMAL
from gradrl.k3_graph import Topology

RNG = np.random.default_rng(0)
DISRUPTIVE = {"BLOCK_SOURCE", "RESTORE_PLC_STATE", "ISOLATE_PLC_NETWORK", "EMERGENCY_SHUTDOWN"}


def ci(x):
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    if not len(x):
        return {"value": None, "ci95": [None, None], "n": 0}
    m = RNG.integers(0, len(x), (10000, len(x)))
    return {"value": float(x.mean()), "ci95": [float(np.quantile(x[m].mean(1), .025)), float(np.quantile(x[m].mean(1), .975))],
            "n": int(len(x))}


def appropriate(cls: str, actions: set) -> bool:
    need = []
    if any(t in cls for t in ("T0855", "T0836", "T0813")):
        need.append({"RESTORE_PLC_STATE", "ISOLATE_PLC_NETWORK", "EMERGENCY_SHUTDOWN"})
    if "T0856" in cls or "T0814" in cls:
        need.append({"BLOCK_SOURCE", "VERIFY_SENSORS", "VERIFY_HMI", "ISOLATE_PLC_NETWORK"})
    return all(actions & n for n in need) if need else bool(actions & DISRUPTIVE)


def main(config: str, tail: int, pre: int, live: str, out_name: str) -> None:
    cfg = load_config(config)
    d = pd.read_csv(cfg.results_dir / live / "decisions.csv", low_memory=False)
    d["t"] = pd.to_datetime(d["t"], format="mixed")
    topo = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml")
    if cfg["dataset"]["type"] == "swat":
        meta = {a["id"]: {"exp": {topo.feature_asset[t] for t in a["points"] if t in topo.feature_asset}}
                for a in load_yaml(cfg.resolve(cfg["dataset"]["attacks"]))["attacks"] if a["technique"]}
    else:
        procs = load_yaml(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "procedures.yaml")["techniques"]
        meta = {}
        for a in d.loc[d["attack"] >= 0, "attack"].unique():
            c = d.loc[d["attack"] == a, "cls"].iloc[0]
            meta[int(a)] = {"exp": {topo.feature_asset[f] for f in procs.get(c, {}).get("expected_features", [])
                                    if f in topo.feature_asset}}
    alarm = d["status"] != "NORMAL"
    rows = []
    for a, g in d[d["attack"] >= 0].groupby("attack"):
        if g["cls"].iloc[0] in ("UNMATCHED",):
            continue
        lo, hi = g.index[0], g.index[-1]
        win = d.loc[lo: min(hi + tail, len(d) - 1)]                  # attack + tail for the response
        al = win.loc[lo:hi][alarm.loc[lo:hi]]
        # incident view: an alarm that is already running when the labelled attack starts (iTrust
        # labels can lag the first physical effect) belongs to the same incident; its responses
        # count for the attack. Bounded to `pre` rows before the labelled start.
        lo_inc = lo
        while lo_inc > max(0, lo - pre) and alarm.loc[lo_inc] and alarm.loc[lo_inc - 1]:
            lo_inc -= 1
        win_inc = d.loc[lo_inc: min(hi + tail, len(d) - 1)]
        acts = win[win["action"] != "MONITOR"]

        def executed_in(w):
            a_ = w[w["action"] != "MONITOR"]
            return set(a_.loc[a_["mode"] == "AUTONOMOUS", "action"]) | \
                {x for s in w["approved"].dropna() for x in str(s).split("|") if x}

        executed = executed_in(win)
        executed_inc = executed_in(win_inc)
        tech = al["technique"].mode().iloc[0] if len(al) else None
        tgt = al["target"].dropna().mode().iloc[0] if len(al) and al["target"].notna().any() else None
        acts_inc = win_inc[win_inc["action"] != "MONITOR"]
        first_resp = acts_inc[acts_inc["action"].isin(DISRUPTIVE | {"VERIFY_SENSORS", "VERIFY_HMI"})]
        rows.append({
            "attack": int(a), "class": g["cls"].iloc[0], "split": g["split"].iloc[0], "seconds": int(hi - lo + 1),
            "detected": bool(len(al)), "delay_s": float(al.index[0] - lo) if len(al) else np.nan,
            "by_invariant_first": bool(len(al) and isinstance(al["invariants"].iloc[0], str) and al["invariants"].iloc[0] != ""),
            "technique": tech, "technique_correct": (tech == g["cls"].iloc[0]) if tech else np.nan,
            "target": tgt, "location_correct": (tgt in meta.get(int(a), {}).get("exp", set())) if tgt and meta.get(int(a), {}).get("exp") else np.nan,
            "first_response": first_resp["action"].iloc[0] if len(first_resp) else None,
            "response_delay_s": float(first_resp.index[0] - lo) if len(first_resp) else np.nan,
            "appropriate_response_strict": appropriate(g["cls"].iloc[0], executed) if len(al) else False,
            "appropriate_response": appropriate(g["cls"].iloc[0], executed_inc) if len(al) else False,
            "incident_started_before_label_s": int(lo - lo_inc),
            "autonomous_actions": int((acts["mode"] == "AUTONOMOUS").sum()),
            "human_requests": int((acts["mode"] == "HUMAN_APPROVAL").sum()),
            "peak_risk": float(win["risk"].max()), "executed": sorted(executed),
        })
    A = pd.DataFrame(rows)
    out = {"attacks": len(A)}
    for scope, sub in (("all", A), ("unseen_test", A[A["split"] == "test"]), ("val", A[A["split"] == "val"])):
        if not len(sub):
            continue
        det = sub[sub["detected"]]
        out[scope] = {"detection_rate": ci(sub["detected"].astype(float)),
                      "detection_delay_s_median": float(det["delay_s"].median()) if len(det) else None,
                      "technique_accuracy": ci(det["technique_correct"].astype(float)),
                      "location_accuracy": ci(det["location_correct"].astype(float)),
                      "appropriate_response_rate": ci(det["appropriate_response"].astype(float)),
                      "appropriate_response_rate_strict": ci(det["appropriate_response_strict"].astype(float)),
                      "response_delay_s_median": float(det["response_delay_s"].median()) if len(det) else None,
                      "share_with_human_request": ci((det["human_requests"] > 0).astype(float)),
                      "peak_risk_mean": float(det["peak_risk"].mean()) if len(det) else None}
    # normal operation (attack-period normal rows, excluding recovery grace and the maintenance window)
    nm = (d["cls"] == NORMAL) & (~d["split"].isin(["grace", "recal", "excluded"]))
    days = nm.sum() / 86400
    on = alarm & nm
    onsets = int(((on.astype(int).diff() == 1) & nm).sum())
    dn = d[nm & (d["action"] != "MONITOR")]
    out["normal_operation"] = {"days": round(float(days), 2), "false_incidents_per_day": onsets / days,
                               "disruptive_actions_per_day": float(dn["action"].isin(DISRUPTIVE).sum() / days),
                               "disruptive_actions_per_false_incident": float(dn["action"].isin(DISRUPTIVE).sum() / max(onsets, 1)),
                               "human_requests_per_day": float((dn["mode"] == "HUMAN_APPROVAL").sum() / days),
                               "alarm_time_share": float(on.sum() / nm.sum())}
    out["latency_ms"] = {"p50": float(d["latency_ms"].median()), "p99": float(d["latency_ms"].quantile(.99))}
    out["per_attack"] = A.replace({np.nan: None}).to_dict("records")
    (cfg.results_dir / out_name).write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != "per_attack"}, indent=1))
    print(A[["attack", "class", "split", "detected", "delay_s", "technique", "technique_correct", "location_correct",
             "first_response", "response_delay_s", "appropriate_response_strict", "appropriate_response", "human_requests", "peak_risk"]].to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="swat")
    ap.add_argument("--tail", type=int, default=300)
    ap.add_argument("--pre", type=int, default=300, help="max rows an incident may start before the labelled attack")
    ap.add_argument("--live", default="live", help="folder with decisions.csv (e.g. live_v2.0)")
    ap.add_argument("--out", default="live_analysis.json")
    a = ap.parse_args()
    main(a.config, a.tail, a.pre, a.live, a.out)
