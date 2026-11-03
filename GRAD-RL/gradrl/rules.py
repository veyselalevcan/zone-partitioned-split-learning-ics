"""IFTTT rule engine: IF <conditions on detection, topology and telemetry> THEN <effects>.

Rules serve three purposes:
  * explanation  - every fired rule contributes a "because" sentence to the XAI report
  * shield       - the union of allowed actions (minus denied ones) bounds what K4 may do
  * escalation   - physics-based rules can raise the risk (e.g. pressure near the limit)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .config import load_yaml
from .k3_graph import Topology

ALWAYS_ALLOWED = ("MONITOR", "ALERT_OPERATOR")


@dataclass
class RuleContext:
    technique: str
    k1_alarm: bool
    k2_conf: float
    risk: float
    raw: dict[str, float]
    hazard: float = 0.0


@dataclass
class FiredRule:
    id: str
    conditions: list[str]
    consequence: str
    mitigations: list[str]
    allow: list[str]
    deny: list[str]
    escalate_risk: float | None


@dataclass
class RuleOutcome:
    fired: list[FiredRule] = field(default_factory=list)
    allowed: list[str] = field(default_factory=list)
    escalated_risk: float | None = None


class RuleEngine:
    def __init__(self, knowledge_dir: Path, topology: Topology):
        spec = load_yaml(knowledge_dir / "rules.yaml")
        self.actions: dict[str, dict] = spec["actions"]
        self.action_names: list[str] = list(self.actions)
        self.rules: list[dict] = spec["rules"]
        self.topology = topology

    def _check(self, key: str, val, ctx: RuleContext) -> tuple[bool, str]:
        if key == "technique_in":
            return ctx.technique in val, f"technique {ctx.technique} in {val}"
        if key == "technique_contains":
            return val in ctx.technique, f"technique {ctx.technique} involves {val}"
        if key == "weakness_unmitigated":
            w = self.topology.weakness(*val)
            ok = w is not None and not w.get("mitigated")
            return ok, f"{val[0]} has unmitigated {val[1]}"
        if key == "k1_alarm":
            return ctx.k1_alarm == bool(val), f"K1 alarm is {ctx.k1_alarm}"
        if key == "k2_conf_lt":
            return ctx.k2_conf < val, f"K2 confidence {ctx.k2_conf:.2f} < {val}"
        if key == "k2_conf_ge":
            return ctx.k2_conf >= val, f"K2 confidence {ctx.k2_conf:.2f} >= {val}"
        if key == "hazard_ge":
            return ctx.hazard >= val, f"hazard index {ctx.hazard:.2f} >= {val}"
        if key == "risk_ge":
            return ctx.risk >= val, f"risk {ctx.risk:.2f} >= {val}"
        if key in ("raw_ge", "raw_le"):
            (feat, thr), = val.items()
            x = ctx.raw.get(feat)
            if x is None:
                return False, f"{feat} unavailable"
            ok = x >= thr if key == "raw_ge" else x <= thr
            return ok, f"{feat} = {x:.1f} {'>=' if key == 'raw_ge' else '<='} {thr}"
        raise ValueError(f"unknown rule condition: {key}")

    def evaluate(self, ctx: RuleContext) -> RuleOutcome:
        out = RuleOutcome()
        allow, deny = set(ALWAYS_ALLOWED), set()
        for r in self.rules:
            results = [self._check(k, v, ctx) for k, v in r["if"].items()]
            if not all(ok for ok, _ in results):
                continue
            t = r["then"]
            fr = FiredRule(r["id"], [why for _, why in results], t.get("consequence", ""),
                           t.get("mitigations", []), t.get("allow", []), t.get("deny", []),
                           t.get("escalate_risk"))
            out.fired.append(fr)
            allow |= set(fr.allow)
            deny |= set(fr.deny)
            if fr.escalate_risk is not None:
                out.escalated_risk = max(out.escalated_risk or 0.0, fr.escalate_risk)
        out.allowed = [a for a in self.action_names if a in allow and (a not in deny or a in ALWAYS_ALLOWED)]
        return out

    def effects(self, action: str) -> set[str]:
        return set(self.actions[action].get("effects", []))

    def action_mask(self, outcome: RuleOutcome) -> list[bool]:
        return [a in outcome.allowed for a in self.action_names]
