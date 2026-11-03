"""Incident-level response control: one response per incident, re-act only on new evidence.

Without it K4 is queried every `step_seconds` during an alarm and repeats the same blocking
action for as long as the alarm lasts (alarm fatigue, REPORT §3.1). The manager adds two masks
on top of the rule shield:

  de-duplication  an action already issued in this incident (executed or sent for approval) is
                  not issued again unless there is new evidence:
                    - a new target asset or a new technique,
                    - a new invariant violation id,
                    - risk >= risk at the last response + rearm_risk_delta,
                    - the hazard index crossing hazard_high,
                    - strong evidence still present retry_rows after the last response
                      (the response did not work).
  evidence floor  disruptive actions need strong evidence: an invariant violation, or
                  K1 ratio >= strong_ratio, or hazard >= hazard_high, or an alarm that has been
                  active for >= sustained_rows rows of this incident. Weak, short K1 alarms
                  only notify / verify.

The thresholds were fixed on the train/val attacks (every train/val attack reaches strong
evidence), never on the test period.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class IncidentState:
    issued: set[str] = field(default_factory=set)
    targets: set[str] = field(default_factory=set)
    techniques: set[str] = field(default_factory=set)
    invariants: set[str] = field(default_factory=set)
    alarm_rows: int = 0
    last_risk: float | None = None
    hazard_high: bool = False
    rearmed: int = 0
    since_issue: int = 0


class IncidentManager:
    def __init__(self, cfg: dict, disruptive: set[str], always: tuple[str, ...] = ("MONITOR",)):
        self.enabled = bool(cfg.get("enabled", False))
        self.strong_ratio = float(cfg.get("strong_ratio", 2.0))
        self.sustained_rows = int(cfg.get("sustained_rows", 30))
        self.rearm_risk_delta = float(cfg.get("rearm_risk_delta", 1.0))
        self.hazard_high = float(cfg.get("hazard_high", 0.85))
        self.retry_rows = int(cfg.get("retry_rows", 120))
        self.disruptive = set(disruptive)
        self.always = set(always)
        self.reset()

    def reset(self) -> None:
        self.s = IncidentState()
        self._strong = False

    def observe(self, alarm: bool, ratio: float, invariant_ids: list[str], technique: str,
                target: str | None, risk: float, hazard: float) -> list[str]:
        """Update the incident with one active row; return the reasons for re-arming (may be empty)."""
        s, why = self.s, []
        s.alarm_rows += int(alarm)
        if s.issued:
            if target and target not in s.targets:
                why.append(f"new target {target}")
            if technique not in s.techniques:
                why.append(f"new technique {technique}")
            new_inv = set(invariant_ids) - s.invariants
            if new_inv:
                why.append(f"new invariant violation {', '.join(sorted(new_inv))}")
            if s.last_risk is not None and risk >= s.last_risk + self.rearm_risk_delta:
                why.append(f"risk rose to {risk:.1f} (was {s.last_risk:.1f})")
            if hazard >= self.hazard_high and not s.hazard_high:
                why.append(f"hazard index reached {hazard:.2f}")
            s.since_issue += 1
            strong_now = bool(invariant_ids) or ratio >= self.strong_ratio or hazard >= self.hazard_high
            if strong_now and s.since_issue >= self.retry_rows:
                why.append(f"anomaly persists {s.since_issue} s after the last response")
        if target:
            s.targets.add(target)
        s.techniques.add(technique)
        s.invariants |= set(invariant_ids)
        s.hazard_high = s.hazard_high or hazard >= self.hazard_high
        if why:
            s.issued.clear()
            s.rearmed += 1
            s.since_issue = 0
        self._strong = bool(invariant_ids) or ratio >= self.strong_ratio or hazard >= self.hazard_high \
            or s.alarm_rows >= self.sustained_rows
        return why

    def mask(self, actions: list[str]) -> list[bool]:
        if not self.enabled:
            return [True] * len(actions)
        return [a in self.always or (a not in self.s.issued and (self._strong or a not in self.disruptive))
                for a in actions]

    def issued(self, action: str, risk: float) -> None:
        if action not in self.always:
            self.s.issued.add(action)
            self.s.last_risk = risk
            self.s.since_issue = 0

    @property
    def strong(self) -> bool:
        return self._strong
