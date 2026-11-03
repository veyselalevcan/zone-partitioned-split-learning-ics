"""K4 - PPO response agent, rule-shielded action selection and baseline policies."""

from __future__ import annotations

from collections import Counter

import numpy as np
import torch
from stable_baselines3 import PPO

from .k3_graph import UNKNOWN
from .k4_env import FALSE_ALARM, ResponseEnv


def shielded_action(model: PPO, obs: np.ndarray, mask: np.ndarray) -> tuple[int, np.ndarray]:
    """Most probable PPO action among the actions the rule shield allows."""
    with torch.no_grad():
        o = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
        probs = model.policy.get_distribution(o).distribution.probs[0].numpy()
    return int(np.where(mask, probs, -1.0).argmax()), probs


def action_for(env: ResponseEnv, role: str) -> str | None:
    for a in env.actions:
        if env.role[a] == {role}:
            return a
    return None


class PPOPolicy:
    name = "PPO + rule shield (GRAD-RL)"

    def __init__(self, model: PPO):
        self.model = model

    def reset(self) -> None:
        pass

    def act(self, obs, env: ResponseEnv) -> int:
        return shielded_action(self.model, obs, env.action_mask())[0]


class PlaybookPolicy:
    """IFTTT playbook without learning: fixed role order per technique, replayed if needed."""
    name = "IFTTT playbook (rules only)"
    RETRY_AFTER = 2

    def reset(self) -> None:
        self.done: set[str] = set()
        self.waiting = 0

    def _order(self, tech: str) -> list[str]:
        if tech == UNKNOWN:
            return ["notify", "stop_source"]
        roles = ["stop_source"]
        if "T0856" in tech:
            roles.append("verify")
        if any(t in tech for t in ("T0855", "T0836", "T0813", "T0856")):
            roles.append("clear_latch")
        return roles

    def act(self, obs, env: ResponseEnv) -> int:
        allowed = set(env.rule_out.allowed)
        shut = action_for(env, "shutdown")
        if env.h > 1.0 and "clear_latch" in self.done and shut in allowed:
            return env.A[shut]
        order = self._order(env.technique) if env.technique != "Normal" else []
        for role in order:
            a = action_for(env, role)
            if a and a in allowed and role not in self.done:
                self.done.add(role)
                return env.A[a]
        if order:
            self.waiting += 1
            if self.waiting > self.RETRY_AFTER:
                self.done.clear()
                self.waiting = 0
        return env.A["MONITOR"]


class MonitorOnlyPolicy:
    name = "Monitor only (alert-only IDS)"

    def reset(self) -> None:
        pass

    def act(self, obs, env) -> int:
        return env.A["MONITOR"]


class ShutdownPolicy:
    name = "Shutdown on every alarm"
    shield = False

    def reset(self) -> None:
        pass

    def act(self, obs, env) -> int:
        return env.A[action_for(env, "shutdown")]


class RandomPolicy:
    name = "Random (within shield)"

    def __init__(self, seed: int = 0):
        self.rng = np.random.default_rng(seed)

    def reset(self) -> None:
        pass

    def act(self, obs, env) -> int:
        return int(self.rng.choice(np.flatnonzero(env.action_mask())))


def evaluate(policy, env: ResponseEnv, repeats: int = 5, fa_episodes: int = 100, seed: int = 1000) -> dict:
    """Every held-out attack episode `repeats` times, plus `fa_episodes` false alarms."""
    env.shield = getattr(policy, "shield", True)
    jobs = [e for e in env.bank.episodes for _ in range(repeats)] + [FALSE_ALARM] * fa_episodes
    per: dict[str, dict] = {}
    episodes = []                       # per-episode records (same seeds for every policy -> paired tests)
    for k, ep in enumerate(jobs):
        obs, _ = env.reset(seed=seed + k, options={"episode": ep})
        policy.reset()
        done, ret, first = False, 0.0, None
        while not done:
            a = policy.act(obs, env)
            name = env.actions[a]
            if first is None and name not in ("MONITOR", "ALERT_OPERATOR"):
                first = name
            obs, r, term, trunc, info = env.step(a)
            ret += r
            done = term or trunc
        key = env.scenario
        episodes.append({"k": k, "scenario": key, "return": ret, "outcome": info["outcome"]})
        d = per.setdefault(key, {"returns": [], "outcomes": Counter(), "steps": [], "first": Counter()})
        d["returns"].append(ret)
        d["outcomes"][info["outcome"]] += 1
        d["steps"].append(info["t"])
        d["first"][first or "none"] += 1
    env.shield = True
    out = {}
    for k, d in per.items():
        n = len(d["returns"])
        out[k] = {"episodes": n, "mean_return": float(np.mean(d["returns"])),
                  "outcomes": {o: c / n for o, c in d["outcomes"].items()}, "mean_steps": float(np.mean(d["steps"])),
                  "first_disruptive_action": dict(d["first"].most_common(3))}
    att = [k for k in out if k != FALSE_ALARM]
    w = np.array([out[k]["episodes"] for k in att], dtype=float)
    summary = {
        "mean_return_attacks": float(np.average([out[k]["mean_return"] for k in att], weights=w)),
        "contained": float(np.average([out[k]["outcomes"].get("contained", 0) for k in att], weights=w)),
        "safety_incidents": float(np.average([out[k]["outcomes"].get("safety_incident", 0) for k in att], weights=w)),
        "shutdowns_on_attacks": float(np.average([out[k]["outcomes"].get("shutdown", 0) for k in att], weights=w)),
        "false_alarm_return": out.get(FALSE_ALARM, {}).get("mean_return"),
        "false_alarm_disrupted": out.get(FALSE_ALARM, {}).get("outcomes", {}).get("false_alarm_disrupted", 0.0)
                                 + out.get(FALSE_ALARM, {}).get("outcomes", {}).get("shutdown", 0.0),
    }
    return {"summary": summary, "per_scenario": out, "episodes": episodes}
