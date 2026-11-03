"""Safety gate: decides whether a recommended action runs autonomously or waits for a human.

  risk >= human_approval_risk (default 9.0)   -> HUMAN_APPROVAL
  action in always_human_actions (irreversible)-> HUMAN_APPROVAL
  action == MONITOR                            -> NO_ACTION
  otherwise                                    -> AUTONOMOUS
"""

from __future__ import annotations

from dataclasses import dataclass, field

AUTONOMOUS, HUMAN, NO_ACTION = "AUTONOMOUS", "HUMAN_APPROVAL", "NO_ACTION"


@dataclass
class GateDecision:
    action: str
    mode: str
    reasons: list[str] = field(default_factory=list)


def gate(action: str, risk: float, cfg: dict) -> GateDecision:
    reasons = []
    if risk >= cfg["human_approval_risk"]:
        reasons.append(f"risk {risk:.1f} >= {cfg['human_approval_risk']:.1f}")
    if action in cfg["always_human_actions"]:
        reasons.append(f"{action} is irreversible")
    if reasons and action != "MONITOR":
        return GateDecision(action, HUMAN, reasons)
    if action == "MONITOR":
        return GateDecision(action, NO_ACTION, reasons or ["no intervention recommended"])
    return GateDecision(action, AUTONOMOUS, [f"risk {risk:.1f} < {cfg['human_approval_risk']:.1f} and action is reversible"])
