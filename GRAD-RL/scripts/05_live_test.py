"""Live test: stream a whole recorded period through the full GRAD-RL pipeline.

Every row goes through K1 -> invariants -> K2 -> K3 -> rules -> K4 -> gate exactly as in
deployment. A simulated operator approves human-approval requests after
`--approve-delay` seconds. Recorded data cannot react to actions, so the test measures
the quality and timing of the decisions, not their physical effect (see K4 evaluation).

Outputs (results/<dataset>/live/):
  decisions.csv     one line per row: status, K1 ratio, invariants, technique, target, risk,
                    hazard, action, gate mode, approvals
  incidents.jsonl   full XAI report at the first decision and at every action change

Usage:  python scripts/05_live_test.py --config swat [--period attack|all] [--approve-delay 10]
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gradrl.config import load_config
from gradrl.data import load_frame
from gradrl.gate import HUMAN
from gradrl.pipeline import GradRL
from gradrl.xai import to_dict


def main(config: str, period: str, approve_delay: int) -> None:
    cfg = load_config(config)
    df, _ = load_frame(cfg)
    g = GradRL(cfg)
    topo, acts = g.risk_engine.topology, g.rules.actions
    if period == "attack" and "_file" in df:
        df = df[df["_file"] == "attack"].reset_index(drop=True)       # SWaT: Dec 28 - Jan 2 (attack-period file)
    X = df[g.features].to_numpy(dtype=np.float64)
    out = cfg.results_dir / "live"
    out.mkdir(parents=True, exist_ok=True)
    pending: dict[str, int] = {}
    last_action, t0 = None, time.time()
    with open(out / "decisions.csv", "w", newline="") as fcsv, open(out / "incidents.jsonl", "w") as fj:
        w = csv.writer(fcsv)
        w.writerow(["row", "t", "label", "attack", "cls", "split", "status", "k1_alarm", "k1_ratio", "invariants",
                    "technique", "confidence", "target", "risk", "hazard", "action", "mode", "approved", "latency_ms"])
        for i in range(len(df)):
            s = time.perf_counter()
            d = g.step(X[i], str(df["_t"].iloc[i]))
            lat = (time.perf_counter() - s) * 1000
            approved = []
            for a, due in list(pending.items()):                     # simulated operator
                if i >= due:
                    g.execute(a)
                    approved.append(a)
                    del pending[a]
            if d is None:
                continue
            if d.gate.mode == HUMAN and d.action != "MONITOR" and d.action not in pending:
                pending[d.action] = i + approve_delay
            w.writerow([i, d.timestamp, df["_label"].iloc[i], int(df["_attack"].iloc[i]), df["_cls"].iloc[i],
                        df["_split"].iloc[i], d.status, int(d.extra.get("k1_alarm", d.k1_alarm)), round(d.k1_ratio, 3),
                        "|".join(v.id for v in d.invariants), d.technique, round(d.k2_conf, 3), d.target or "",
                        round(d.risk, 2), round(d.hazard, 3), d.action, d.gate.mode, "|".join(approved), round(lat, 2)])
            if d.action != "MONITOR" and d.action != last_action:
                fj.write(json.dumps({"row": i, "attack": int(df["_attack"].iloc[i]), "cls": df["_cls"].iloc[i],
                                     "report": to_dict(d, topo, acts)}, default=str) + "\n")
            if d.action != "MONITOR":
                last_action = d.action
            elif d.status == "NORMAL":
                last_action = None
            if i % 20000 == 0:
                print(f"  row {i}/{len(df)}  {time.time() - t0:.0f}s", flush=True)
    print(f"done: {len(df)} rows in {time.time() - t0:.0f}s -> {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="swat")
    ap.add_argument("--period", default="attack", choices=["attack", "all"])
    ap.add_argument("--approve-delay", type=int, default=10)
    a = ap.parse_args()
    main(a.config, a.period, a.approve_delay)
