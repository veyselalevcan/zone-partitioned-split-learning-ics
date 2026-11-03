"""GRAD-RL demo API: replays recorded attacks through the full pipeline in real time.

Run:  uvicorn api.server:app --port 8000      (from the GRAD-RL folder)

Endpoints
  GET  /health                      loaded dataset, replay status
  GET  /attacks?dataset=swat        replayable attacks (id, class, split, start)
  POST /replay {dataset, attack, speed, lead}   start a replay (speed = rows per second)
  POST /stop                        stop the replay
  GET  /state?since=N               new timeline points since N, latest report, pending approvals, log
  GET  /topology                    graph nodes/edges for the dashboard
  POST /approve {action, approve}   operator decision on a pending human-approval action
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gradrl.config import load_config
from gradrl.data import NORMAL, load_frame
from gradrl.gate import HUMAN
from gradrl.pipeline import GradRL
from gradrl.xai import narrative, to_dict

app = FastAPI(title="GRAD-RL demo API", version="2.0")


class Runtime:
    def __init__(self):
        self.lock = threading.Lock()
        self.dataset: str | None = None
        self.cfg = self.frame = self.pipeline = None
        self.thread: threading.Thread | None = None
        self.stop_flag = threading.Event()
        self.reset_state()

    def reset_state(self):
        self.timeline: list[dict] = []
        self.latest: dict | None = None
        self.pending: dict[str, dict] = {}
        self.log: list[dict] = []
        self.running = False
        self.attack: int | None = None
        self.attack_window: tuple[str, str] | None = None

    def load(self, dataset: str):
        if self.dataset == dataset:
            return
        cfg = load_config(dataset)
        frame, _ = load_frame(cfg)
        self.cfg, self.frame, self.pipeline, self.dataset = cfg, frame, GradRL(cfg), dataset


rt = Runtime()


class ReplayReq(BaseModel):
    dataset: str = "swat"
    attack: int
    speed: float = 20.0
    lead: int = 120
    tail: int = 300


class ApproveReq(BaseModel):
    action: str
    approve: bool = True


def _run(rows: np.ndarray, lo: int, hi: int, speed: float):
    g, f = rt.pipeline, rt.frame
    X = f[g.features].to_numpy(dtype=np.float64)
    topo, acts = g.risk_engine.topology, g.rules.actions
    period = 1.0 / max(speed, 0.1)
    for i in range(lo, hi):
        if rt.stop_flag.is_set():
            break
        t0 = time.perf_counter()
        ts = str(f["_t"].iloc[i])
        d = g.step(X[i], ts)
        if d is not None:
            rep = to_dict(d, topo, acts)
            point = {"n": len(rt.timeline), "t": ts, "row": int(i), "in_attack": bool(rows[0] <= i <= rows[-1]),
                     "k1_ratio": round(d.k1_ratio, 3), "risk": round(d.risk, 2), "hazard": round(d.hazard, 3),
                     "status": d.status, "technique": d.technique, "confidence": round(d.k2_conf, 3),
                     "action": d.action, "mode": d.gate.mode, "target": d.target}
            with rt.lock:
                rt.timeline.append(point)
                if d.status != "NORMAL" or d.action != "MONITOR":
                    rt.latest = {"report": rep, "narrative": narrative(d, topo, acts)}
                if d.action != "MONITOR":
                    rt.log.append({"t": ts, "action": d.action, "mode": d.gate.mode, "risk": round(d.risk, 2)})
                    if d.gate.mode == HUMAN and d.action not in rt.pending:
                        rt.pending[d.action] = {"t": ts, "risk": round(d.risk, 2), "reasons": d.gate.reasons}
        time.sleep(max(0.0, period - (time.perf_counter() - t0)))
    rt.running = False


@app.get("/health")
def health():
    return {"status": "ok", "dataset": rt.dataset, "running": rt.running, "attack": rt.attack}


@app.get("/attacks")
def attacks(dataset: str = "swat"):
    with rt.lock:
        rt.load(dataset)
    f = rt.frame
    att = f[(f["_cls"] != NORMAL) & (f["_cls"] != "UNMATCHED")]
    out = []
    for aid, gdf in att.groupby("_attack"):
        out.append({"attack": int(aid), "class": str(gdf["_cls"].iloc[0]), "split": str(gdf["_split"].iloc[0]),
                    "start": str(gdf["_t"].iloc[0]), "rows": int(len(gdf))})
    return out


@app.post("/replay")
def replay(req: ReplayReq):
    if rt.running:
        rt.stop_flag.set()
        rt.thread.join(timeout=5)
    with rt.lock:
        rt.load(req.dataset)
        rows = np.flatnonzero(rt.frame["_attack"].to_numpy() == req.attack)
        if not len(rows):
            raise HTTPException(404, f"attack {req.attack} not found")
        rt.reset_state()
        rt.pipeline.reset()
        rt.attack = req.attack
        rt.attack_window = (str(rt.frame["_t"].iloc[rows[0]]), str(rt.frame["_t"].iloc[rows[-1]]))
        rt.running = True
    rt.stop_flag.clear()
    lo, hi = max(0, rows[0] - req.lead), min(len(rt.frame), rows[-1] + req.tail)
    rt.thread = threading.Thread(target=_run, args=(rows, lo, hi, req.speed), daemon=True)
    rt.thread.start()
    return {"started": True, "attack": req.attack, "rows": int(hi - lo), "window": rt.attack_window}


@app.post("/stop")
def stop():
    rt.stop_flag.set()
    return {"stopped": True}


@app.get("/state")
def state(since: int = 0):
    with rt.lock:
        return {"dataset": rt.dataset, "running": rt.running, "attack": rt.attack, "attack_window": rt.attack_window,
                "points": rt.timeline[since:], "total": len(rt.timeline), "latest": rt.latest,
                "pending": rt.pending, "log": rt.log[-50:]}


@app.get("/topology")
def topology():
    if rt.pipeline is None:
        raise HTTPException(409, "no dataset loaded")
    topo = rt.pipeline.risk_engine.topology
    return {"nodes": [{"id": a, "name": d.get("name", a), "level": d.get("level", ""),
                       "betweenness": round(topo.betweenness.get(a, 0.0), 3)} for a, d in topo.assets.items()],
            "edges": [{"src": u, "dst": v, "type": d.get("type", "")} for u, v, d in topo.g.edges(data=True)]}


@app.post("/approve")
def approve(req: ApproveReq):
    with rt.lock:
        if req.action not in rt.pending:
            raise HTTPException(404, f"no pending {req.action}")
        rt.pending.pop(req.action)
        if req.approve:
            rt.pipeline.execute(req.action)
        rt.log.append({"t": time.strftime("%H:%M:%S"), "action": req.action,
                       "mode": "APPROVED_BY_OPERATOR" if req.approve else "REJECTED_BY_OPERATOR", "risk": None})
    return {"ok": True}
