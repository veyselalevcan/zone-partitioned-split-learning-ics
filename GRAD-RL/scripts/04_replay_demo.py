"""Replay held-out attacks row by row through the full pipeline and write XAI reports.

For each selected attack the replay starts `lead_s` seconds before the attack, runs
K1 -> K2 -> K3 -> rules -> K4 -> gate on every row, and records the explained decisions.
Actions approved by the gate are assumed executed; human-approval actions are recorded
as pending (no operator in the loop during the replay).

Usage:  python scripts/04_replay_demo.py --config swat [--attacks 7 30] [--lead 120]
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gradrl.config import load_config
from gradrl.data import NORMAL, load_frame
from gradrl.pipeline import GradRL
from gradrl.xai import narrative, to_dict


def main(config: str, attacks: list[int] | None, lead: int, tail: int) -> None:
    cfg = load_config(config)
    df, _ = load_frame(cfg)
    g = GradRL(cfg)
    topo, acts = g.risk_engine.topology, g.rules.actions
    if not attacks:
        att = df[(df["_split"] == "test") & (df["_cls"] != NORMAL)]
        attacks = sorted(att["_attack"].unique().tolist())
    out_dir = cfg.results_dir / "replays"
    out_dir.mkdir(exist_ok=True)
    summary = []
    for aid in attacks:
        rows = np.flatnonzero(df["_attack"].to_numpy() == aid)
        if not len(rows):
            print(f"attack {aid}: not found")
            continue
        lo, hi = max(0, rows[0] - lead), min(len(df), rows[-1] + tail)
        g.reset()
        X = df[g.features].to_numpy(dtype=np.float64)
        decisions, lat, first_alarm = [], [], None
        for i in range(lo, hi):
            t0 = time.perf_counter()
            d = g.step(X[i], str(df["_t"].iloc[i]))
            lat.append((time.perf_counter() - t0) * 1000)
            if d is None:
                continue
            if d.status != "NORMAL" and first_alarm is None and rows[0] <= i <= rows[-1]:
                first_alarm = i              # first alarm inside the attack window
            if d.action != "MONITOR" or (d.status != "NORMAL" and len(decisions) < 3):
                decisions.append({"row": int(i), "in_attack": bool(rows[0] <= i <= rows[-1]),
                                  "report": to_dict(d, topo, acts), "narrative": narrative(d, topo, acts)})
        rec = {"attack": int(aid), "class": str(df["_cls"].iloc[rows[0]]), "rows": int(len(rows)),
               "detected": first_alarm is not None,
               "detection_delay_s": None if first_alarm is None else int(first_alarm - rows[0]),
               "actions": [(x["report"]["response"]["action"], x["report"]["response"]["mode"]) for x in decisions
                           if x["report"]["response"]["action"] != "MONITOR" and x["in_attack"]][:8],
               "alarms_before_attack": int(sum(1 for x in decisions if not x["in_attack"] and x["row"] < rows[0])),
               "latency_ms_p50": float(np.percentile(lat, 50)), "latency_ms_p99": float(np.percentile(lat, 99))}
        summary.append(rec)
        (out_dir / f"attack_{aid}.json").write_text(json.dumps({"summary": rec, "decisions": decisions}, indent=2, default=str))
        print(f"\n=== attack {aid} ({rec['class']}) detected={rec['detected']} delay={rec['detection_delay_s']}s "
              f"latency p50={rec['latency_ms_p50']:.1f}ms p99={rec['latency_ms_p99']:.1f}ms")
        first = next((x for x in decisions if x["in_attack"] and x["report"]["response"]["action"] != "MONITOR"),
                     decisions[0] if decisions else None)
        if first:
            print(first["narrative"])
        print("actions:", rec["actions"])
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="swat")
    ap.add_argument("--attacks", type=int, nargs="*")
    ap.add_argument("--lead", type=int, default=120)
    ap.add_argument("--tail", type=int, default=300)
    a = ap.parse_args()
    main(a.config, a.attacks, a.lead, a.tail)
