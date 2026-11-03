"""End-to-end streaming pipeline: one telemetry row in, one explained decision out.

  row -> window -> K1 (score, culprit sensors/asset) -> K2 (technique probabilities)
      -> K3 (technique on the topology, cascade, CVSS-based risk) -> IFTTT rules
      -> K4 (PPO action inside the rule shield) -> gate -> Decision
The K4 observation is built exactly as in gradrl.k4_env.ResponseEnv._obs.
"""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from .config import Config
from .data import NORMAL, load_scaler
from .gate import HUMAN, GateDecision, gate
from .hazard import HazardIndex
from .incident import IncidentManager
from .k1_detector import K1Detector, Persistence
from .k2_classifier import K2Classifier
from .k3_graph import UNKNOWN, RiskEngine, RiskResult
from .k4_agent import shielded_action
from .rules import RuleContext, RuleEngine, RuleOutcome


@dataclass
class Decision:
    timestamp: str
    status: str                                     # NORMAL | ATTACK | UNKNOWN_ANOMALY | K2_ONLY_ALERT
    k1_ratio: float                                 # K1 score / threshold
    k1_alarm: bool
    culprits: list[tuple[str, float, float, float]] # (feature, error share, value, normal median)
    target: str | None                              # asset owning the top culprit
    probs: dict[str, float]
    technique: str
    k2_conf: float
    k2_explanation: list[tuple[str, float]]
    hazard: float
    risk_result: RiskResult
    rules: RuleOutcome
    risk: float
    action: str
    action_probs: dict[str, float]
    shield_override: str | None
    gate: GateDecision
    extra: dict = field(default_factory=dict)
    invariants: list = field(default_factory=list)      # active physics / logic violations


class GradRL:
    INVARIANT_EVIDENCE = 10.0       # score ratio assigned to an invariant violation
    RESET_AFTER_QUIET = 300         # rows without alarm after which an incident is considered closed

    def __init__(self, cfg: Config, agent=None):
        from stable_baselines3 import PPO

        self.cfg = cfg
        art = cfg.artifacts_dir
        kd = cfg.resolve(cfg["k3"]["knowledge_dir"])
        self.features = json.loads((art / "features.json").read_text())
        self.scaler = load_scaler(art / "scaler.joblib")
        self.k1 = K1Detector.load(art)
        self.k2 = K2Classifier.load(art)
        self.risk_engine = RiskEngine(kd, cfg["k3"])
        self.rules = RuleEngine(kd, self.risk_engine.topology)
        self.agent = agent or PPO.load(art / "k4_ppo.zip", device="cpu")
        self.hazard = HazardIndex(cfg["k4"]["hazard"], self.features, self.scaler.center)
        self.inv = self.k2l = None
        if cfg.raw.get("invariants") and (art / "invariants.json").exists():
            from .invariants import InvariantSet
            self.inv = InvariantSet(cfg.resolve(cfg["invariants"]), self.features).load_params(art / "invariants.json")
            if cfg["k2"].get("mode") == "local":
                from .k2_local import K2Local
                self.k2l = K2Local(self.features, self.risk_engine.topology.feature_asset,
                                   cfg["k2"]["actuator_regex"], self.inv.meta, cfg["k2"]).load(art)
        self.classes = [NORMAL] + self.k2l.classes if self.k2l else list(self.k2.classes)
        self.T = int(cfg["window"]["length"])
        p = cfg["k1"]["persistence"]
        self.persistence = Persistence(p["k"], p["n"])
        self.k4_every = int(cfg["k4"]["step_seconds"] / cfg["dataset"]["sample_period_s"])
        roles = {a: self.rules.effects(a) for a in self.rules.action_names}
        self.tracked = [a for a in self.rules.action_names if roles[a] - {"notify"}]
        disruptive = {a for a in self.rules.action_names if roles[a] & {"stop_source", "clear_latch", "isolate", "shutdown"}}
        self.incident = IncidentManager(cfg["k4"].get("incident", {}), disruptive)
        self.reset()

    def reset(self) -> None:
        self.buf: deque[np.ndarray] = deque(maxlen=self.T)
        self.hist: deque[np.ndarray] = deque(maxlen=self.inv.history if self.inv else 1)
        self.persistence.reset()
        self.k2_streak = 0
        self.incident_rows = 0
        self.flags = {a: False for a in self.tracked}
        self.alerted = False
        self.last_action = "MONITOR"
        self.quiet = 0
        self.incident.reset()

    def execute(self, action: str) -> None:
        """Record that an action was carried out (autonomously or after human approval)."""
        if action == "ALERT_OPERATOR":
            self.alerted = True
        if action in self.flags:
            self.flags[action] = True

    def step(self, row: np.ndarray, timestamp: str = "") -> Decision | None:
        self.buf.append(np.asarray(row, dtype=np.float64))
        self.hist.append(self.buf[-1])
        if len(self.buf) < self.T:
            return None
        raw = np.stack(self.buf)
        w = self.scaler.transform(raw)[None]

        # K1
        score, contrib = self.k1.score(w)
        ratio, contrib = float(score[0] / self.k1.threshold), contrib[0]
        alarm = self.persistence.update(ratio > 1.0)
        order = np.argsort(-contrib)[:3]
        culprits = [(self.features[i], float(contrib[i]), float(raw[-1, i]), float(self.scaler.center[i])) for i in order]
        target = self.risk_engine.topology.feature_asset.get(culprits[0][0])

        # Invariant layer: physics / control-logic checks on the raw history
        viol, flags = [], np.zeros((1, 0), dtype=bool)
        if self.inv is not None and len(self.hist) > self.inv.W:
            H = np.stack(self.hist)
            flags = self.inv.evaluate(H)[-1:]
            if flags.any():
                viol = self.inv.violations(H)
        k1_alarm = alarm
        alarm = alarm or bool(viol)

        # K2: stage-local (if configured) or global
        if self.k2l is not None:
            lf, loc = self.k2l.featurize(contrib[None], np.array([ratio]), flags, raw[-1:], w)
            target = str(loc[0])
            if alarm:
                pv = np.r_[0.0, self.k2l.predict_proba(lf)[0]]
            else:
                pv = np.r_[1.0, np.zeros(len(self.k2l.classes))]
            wf = lf[0]
        else:
            wf = self.k2.featurize(w)[0]
            pv = self.k2.predict_proba(wf[None])[0]
        probs = dict(zip(self.classes, map(float, pv)))
        top = max(probs, key=probs.get)
        if not alarm and top != NORMAL and probs[top] >= self.cfg["k2"]["k2_only_min_prob"]:
            self.k2_streak += 1
        else:
            self.k2_streak = 0
        k2_only = self.k2_streak >= self.cfg["k2"]["k2_only_consecutive"]
        active = alarm or k2_only

        # K3 + rules
        # a level whose mass balance is violated is not trusted for the hazard index
        untrusted = {d["level"] for d in (self.inv.meta if self.inv else [])
                     if d["kind"] == "balance" and d["id"] in {v.id for v in viol}}
        h = float(self.hazard(raw[-1:], exclude=untrusted)[0])
        # a violated physics/logic invariant is deterministic evidence: at least 10x threshold
        ev_ratio = max(ratio, self.INVARIANT_EVIDENCE) if viol else ratio
        rr = self.risk_engine.risk(probs, alarm, ev_ratio, target if active else None)
        ctx = RuleContext(rr.technique, alarm, float(pv.max()), rr.risk,
                          dict(zip(self.features, raw[-1].tolist())), hazard=h)
        ro = self.rules.evaluate(ctx)
        risk = max(rr.risk, ro.escalated_risk or 0.0)
        if self.k2l is not None:
            k2_expl = self.k2l.explain(wf, rr.technique) if active and rr.technique in self.k2l.classes else []
        else:
            k2_expl = self.k2.explain(wf, rr.technique) if active and rr.technique in self.k2.classes else []

        # K4: one decision every step_seconds during an incident
        action, action_probs, override, rearm = "MONITOR", {}, None, []
        if active:
            self.incident_rows += 1
            rearm = self.incident.observe(alarm, ratio, [v.id for v in viol], rr.technique, target, risk, h)
            if (self.incident_rows - 1) % self.k4_every == 0 or (rearm and self.incident.enabled):
                a_bar = (rr.evidence_factor - 0.5) * 2
                t = min(1.0, (self.incident_rows // self.k4_every) / self.cfg["k4"]["max_steps"])
                obs = np.array([a_bar, float(alarm), *pv, risk / 10.0, min(h, 2.0) / 2.0, float(h >= 0.85),
                                *[float(self.flags[a]) for a in self.tracked], float(self.alerted), t], dtype=np.float32)
                mask = np.array(self.rules.action_mask(ro)) & np.array(self.incident.mask(self.rules.action_names))
                a, p = shielded_action(self.agent, obs, mask)
                action = self.rules.action_names[a]
                raw_best = self.rules.action_names[int(p.argmax())]
                override = raw_best if raw_best != action else None
                action_probs = dict(zip(self.rules.action_names, map(float, p)))
                self.incident.issued(action, risk)
        else:
            self.incident_rows = 0
            self.quiet += 1
            if self.quiet == self.RESET_AFTER_QUIET:     # incident closed: forget its response state
                self.flags = {a: False for a in self.tracked}
                self.alerted = False
                self.incident.reset()
        if active:
            self.quiet = 0

        g = gate(action, risk, self.cfg["gate"])
        if g.mode != HUMAN and action != "MONITOR":
            self.execute(action)
        status = "NORMAL"
        if alarm:
            status = "UNKNOWN_ANOMALY" if rr.technique == UNKNOWN else "ATTACK"
        elif k2_only:
            status = "K2_ONLY_ALERT"
        return Decision(timestamp, status, ratio, alarm, culprits, target if active else None, probs, rr.technique,
                        float(pv.max()), k2_expl, h, rr, ro, risk, action, action_probs, override, g,
                        extra={"k1_alarm": k1_alarm, "untrusted_sensors": sorted(untrusted),
                               "strong_evidence": self.incident.strong if active else False, "rearm": rearm},
                        invariants=viol)
