"""K4 - Replay-calibrated response environment (dataset independent).

Each episode starts at a detection and replays one real attack episode:
  * K1/K2 evidence in the observation = the real detector outputs for that attack.
  * The unmitigated physical course = the hazard index recorded during that attack
    (spoofed sensors excluded). Attacks that did not change the plant stay low-hazard.
Actions act through generic effect roles (rules.yaml):
  stop_source  attacker stops (prob. 0.9; certain with isolate)
  clear_latch  controller state returned to the control logic; re-latched next step
               with prob. 0.9 while the attacker is still active
  verify       operator works on verified readings (removes the integrity cost)
  isolate      ongoing cost while the stage is isolated
  shutdown     ends the episode at the action's cost
  notify       operator informed (halves the integrity cost)
Once the cause is cleared the hazard decays at `recovery_rate` per step.
Above the limit (h > 1) a safety incident can occur at every step.
The rule shield and the human-approval gate are part of the loop.
"""

from __future__ import annotations

from dataclasses import dataclass

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from .k3_graph import NORMAL, UNKNOWN, RiskEngine
from .rules import RuleContext, RuleEngine

FALSE_ALARM = "FALSE_ALARM"


@dataclass
class Episode:
    cls: str
    rows: np.ndarray          # (n, 3 + C): ratio, alarm, hazard, probs...
    target: str | None        # culprit asset (most common while alarmed)
    attack: int


class EvidenceBank:
    """Real detector outputs grouped into attack episodes, false alarms and normal stretches."""

    def __init__(self, path, splits: tuple[str, ...], fa_count: int = 40, whole_episodes: bool = False):
        ev = np.load(path, allow_pickle=True)
        self.classes = [str(c) for c in ev["classes"]]
        rows = np.column_stack([ev["ratio"], ev["alarm"].astype(np.float32), ev["hazard"], ev["probs"]]).astype(np.float32)
        in_split = np.isin(ev["split"], splits)
        cls, epi = ev["cls"], ev["episode"]
        self.episodes: list[Episode] = []
        for e in np.unique(epi[in_split & (cls != NORMAL) & (cls != "UNMATCHED")]):
            # whole_episodes: replay the full attack even if only part of it is in `splits`
            # (GRFICS has one episode per technique split chronologically inside the episode)
            m = (epi == e) if whole_episodes else (epi == e) & in_split
            al = ev["alarm"][m]
            if not al.any():
                continue                                          # undetected: K4 is never triggered
            start = int(np.argmax(al))
            ca = ev["culprit_asset"][m][al]
            v, c = np.unique(ca, return_counts=True)
            self.episodes.append(Episode(str(cls[m][0]), rows[m][start:], str(v[c.argmax()]), int(ev["attack"][m][0])))
        nm = np.flatnonzero((cls == NORMAL) & in_split)
        self.normal = rows[nm[: min(len(nm), 200000)]]
        top = nm[np.argsort(-ev["ratio"][nm])[: fa_count * 20]][::20]
        self.false_alarms = []
        for i in top:
            seg = rows[max(nm[0], i - 2): i + 80].copy()
            seg[:6, 1] = 1.0
            self.false_alarms.append(seg)

    def by_class(self) -> dict[str, list[Episode]]:
        out: dict[str, list[Episode]] = {}
        for e in self.episodes:
            out.setdefault(e.cls, []).append(e)
        return out


class ResponseEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, cfg, risk: RiskEngine, rules: RuleEngine, bank: EvidenceBank, seed: int = 0,
                 approval_delay: int = 2, shield: bool = True, unknown_prob: float = 0.1,
                 prob_noise: float = 0.0):
        super().__init__()
        self.cfg, self.risk_engine, self.rules, self.bank = cfg, risk, rules, bank
        k4 = cfg["k4"]
        self.actions = rules.action_names
        self.A = {a: i for i, a in enumerate(self.actions)}
        self.role = {a: rules.effects(a) for a in self.actions}
        self.stride = int(k4["step_seconds"] / cfg["dataset"]["sample_period_s"])
        self.max_steps, self.fa_prob, self.unknown_prob = k4["max_steps"], k4["false_alarm_prob"], unknown_prob
        self.recovery = k4["recovery_rate"]
        self.fa_block_cost = float(k4.get("false_alarm_block_cost", 3.0))
        self.latching = tuple(k4.get("latching_techniques", ["T0855", "T0836", "T0813"]))
        self.integrity = tuple(k4.get("integrity_techniques", ["T0856"]))
        self.gate_risk = cfg["gate"]["human_approval_risk"]
        self.always_human = set(cfg["gate"]["always_human_actions"])
        self.approval_delay, self.shield = approval_delay, shield
        self.rng = np.random.default_rng(seed)
        self.prob_noise = prob_noise          # training-time domain randomisation of K2 outputs
        self.tracked = [a for a in self.actions if self.role[a] - {"notify"}]
        C = len(bank.classes)
        self.obs_dim = 2 + C + 3 + len(self.tracked) + 2
        self.observation_space = spaces.Box(-1.0, 2.0, shape=(self.obs_dim,), dtype=np.float32)
        self.action_space = spaces.Discrete(len(self.actions))
        self.forced: Episode | str | None = None

    # ------------------------------------------------------------------ scenario
    def _pick(self, options) -> tuple[str, Episode | None]:
        opt = (options or {}).get("episode")
        if opt is not None:
            return (FALSE_ALARM, None) if opt == FALSE_ALARM else (opt.cls, opt)
        r = self.rng.random()
        if r < self.fa_prob:
            return FALSE_ALARM, None
        if r < self.fa_prob + self.unknown_prob:
            return UNKNOWN, None
        groups = list(self.bank.by_class().values())          # balance techniques
        g = groups[self.rng.integers(len(groups))]
        e = g[self.rng.integers(len(g))]
        return e.cls, e

    def _synthetic_unknown(self) -> np.ndarray:
        base = self.bank.normal[self.rng.integers(0, len(self.bank.normal) - 400):][:400].copy()
        base[:, 0] = self.rng.uniform(2, 30, len(base))
        base[:, 1] = 1.0
        base[:, 2] = np.clip(0.1 + 0.004 * np.arange(len(base)) * self.rng.uniform(0.5, 2), 0, 1.6)
        return base

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        if seed is not None:
            self.rng = self.np_random
        self.scenario, ep = self._pick(options)
        if self.scenario == FALSE_ALARM:
            self.rows = self.bank.false_alarms[self.rng.integers(len(self.bank.false_alarms))]
            self.target = None
        elif self.scenario == UNKNOWN:
            self.rows, self.target = self._synthetic_unknown(), None
        else:
            self.rows, self.target = ep.rows, ep.target
        self.attack = self.scenario != FALSE_ALARM
        self._attacker = self.attack
        self.latched =self.attack and any(t in self.scenario for t in self.latching)
        self.spoof = self.attack and any(t in self.scenario for t in self.integrity)
        self.ptr = 0
        self.h = float(self.rows[0, 2]) if self.attack else 0.0
        self.t = 0
        self.flags = {a: False for a in self.tracked}
        self.alerted = self.verified = self.isolated = False
        self.pending: list[tuple[int, str]] = []
        self.disruptive_on_fa = 0
        self.outcome = "running"
        self.limit = 12 if self.scenario == FALSE_ALARM else self.max_steps
        self.normal_ptr = int(self.rng.integers(0, len(self.bank.normal) - self.max_steps * self.stride - 1))
        self._observe()
        return self._obs(), {}

    # ------------------------------------------------------------------ evidence / risk
    def _cause_active(self) -> bool:
        return self.attack and (self.attacker_on() or self.latched)

    def attacker_on(self) -> bool:
        return self.attack and self._attacker

    def _observe(self) -> None:
        if self.scenario == FALSE_ALARM or self._cause_active():
            src = self.rows
            row = src[min(self.ptr, len(src) - 1)]
        else:
            row = self.bank.normal[self.normal_ptr + self.t * self.stride]
        if self.prob_noise > 0:
            row = row.copy()
            eps = self.rng.uniform(0, self.prob_noise)
            row[3:] = (1 - eps) * row[3:] + eps * self.rng.dirichlet(np.ones(len(row) - 3))
        self.ev = row
        ratio, alarm, probs = float(row[0]), bool(row[1] > 0.5), row[3:]
        pd_ = dict(zip(self.bank.classes, probs.tolist()))
        rr = self.risk_engine.risk(pd_, alarm or self.t == 0, ratio, self.target)
        ctx = RuleContext(rr.technique, alarm, float(probs.max()), rr.risk, {}, hazard=self.h)
        self.rule_out = self.rules.evaluate(ctx)
        self.risk = max(rr.risk, self.rule_out.escalated_risk or 0.0)
        self.technique = rr.technique
        self.a_bar = (rr.evidence_factor - 0.5) * 2

    def _obs(self) -> np.ndarray:
        alarm, probs = self.ev[1], self.ev[3:]
        flags = [float(self.flags[a]) for a in self.tracked]
        return np.array([self.a_bar, alarm, *probs, self.risk / 10.0, min(self.h, 2.0) / 2.0,
                         float(self.h >= 0.85), *flags, float(self.alerted), self.t / self.max_steps],
                        dtype=np.float32)

    def action_mask(self) -> np.ndarray:
        return np.array(self.rules.action_mask(self.rule_out), dtype=bool)

    # ------------------------------------------------------------------ dynamics
    def _apply(self, a: str) -> tuple[float, bool]:
        cost = float(self.rules.actions[a]["cost"])
        r = self.role[a]
        if a in self.flags:
            self.flags[a] = True
        if "notify" in r:
            self.alerted = True
        if "isolate" in r:
            self.isolated = True
            self._attacker = False
        if "stop_source" in r and self.rng.random() < 0.9:
            self._attacker = False
        if "clear_latch" in r:
            self.latched = False
        if "verify" in r:
            self.verified = True
        if self.scenario == FALSE_ALARM and r - {"notify", "verify"}:
            self.disruptive_on_fa += 1
            if "stop_source" in r:
                cost += self.fa_block_cost    # the "source" was a legitimate host
        return cost, "shutdown" in r

    def step(self, action: int):
        a = self.actions[int(action)]
        reward = 0.0
        if self.shield and not self.action_mask()[int(action)]:
            a, reward = "MONITOR", -1.0
        gated = a != "MONITOR" and (self.risk >= self.gate_risk or a in self.always_human)
        due = [p for p in self.pending if p[0] <= self.t]
        self.pending = [p for p in self.pending if p[0] > self.t]
        todo = [x for _, x in due] + ([] if gated else [a])
        if gated:
            self.pending.append((self.t + self.approval_delay, a))
        for x in todo:
            cost, stop = self._apply(x)
            reward -= cost
            if stop:
                self.outcome = "shutdown"
                return self._obs(), reward, True, False, self._info()

        # attacker re-asserts the effect while still active
        if self.attack and self.attacker_on() and any(t in self.scenario for t in self.latching) and self.rng.random() < 0.9:
            self.latched = True
        self.t += 1
        self.ptr += self.stride
        if self._cause_active():
            rec = self.rows[min(self.ptr, len(self.rows) - 1), 2]
            self.h = max(float(rec), self.h * 0.98) if self.scenario != UNKNOWN else float(rec)
        else:
            self.h *= 1.0 - self.recovery

        # running costs
        reward -= 0.6 * max(0.0, self.h - 0.3)
        if self.latched:
            reward -= 0.5
        if self.spoof and self.attacker_on() and not self.verified:
            reward -= 0.15 if self.alerted else 0.3
        if self.isolated:
            reward -= 1.0

        terminated = truncated = False
        if self.h > 1.0 and self.rng.random() < 0.05 + 0.25 * min(1.0, (self.h - 1.0) / 0.5):
            self.outcome, terminated = "safety_incident", True
            reward -= 200.0
        elif self.attack and not self._cause_active() and self.h < 0.1:
            self.outcome, terminated = "contained", True
            reward += 10.0
        elif self.t >= self.limit:
            truncated = True
            if self.scenario == FALSE_ALARM:
                self.outcome = "false_alarm_handled" if self.disruptive_on_fa == 0 else "false_alarm_disrupted"
            else:
                self.outcome = "not_contained"
                reward -= 20.0
        self._observe()
        return self._obs(), reward, terminated, truncated, self._info()

    def _info(self) -> dict:
        return {"scenario": self.scenario, "outcome": self.outcome, "t": self.t, "hazard": self.h,
                "risk": self.risk, "technique": self.technique, "disruptive_on_fa": self.disruptive_on_fa}
