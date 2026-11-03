"""Physics / control-logic invariant layer (between K1 and K2).

Invariants come from the plant design (knowledge/<ds>/invariants.yaml) and are calibrated
on normal training rows. A violation is held only if it persists `hold_s` rows and is
ignored for `settle_s` rows after the relevant actuator changes state.

Each violation carries evidence about the technique:
  physics  (actuation, balance) -> reported values contradict physics   -> spoofing (T0856)
  control  (logic)              -> actuator contradicts the PLC logic   -> command   (T0855)
and an exact location (the asset of the invariant), used by K2-local, K3 and the XAI.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import load_yaml


def _since_change(state: np.ndarray) -> np.ndarray:
    """Rows since the boolean/int state last changed (large at the start)."""
    idx = np.arange(len(state))
    ch = np.r_[False, state[1:] != state[:-1]]
    last = np.maximum.accumulate(np.where(ch, idx, -10 ** 6))   # no change seen yet -> settled
    return idx - last


def _held(v: np.ndarray, hold: int) -> np.ndarray:
    """True where v has been True for at least `hold` consecutive rows."""
    c = np.zeros(len(v), dtype=int)
    run = 0
    for i, x in enumerate(v):
        run = run + 1 if x else 0
        c[i] = run
    return c >= hold


@dataclass
class Violation:
    id: str
    kind: str
    evidence: str
    asset: str
    detail: str


class InvariantSet:
    def __init__(self, spec_path: Path, features: list[str]):
        spec = load_yaml(spec_path)
        self.settle, self.hold, self.W = int(spec["settle_s"]), int(spec["hold_s"]), int(spec["window_s"])
        self.f = {n: i for i, n in enumerate(features)}
        self.inv = [d for d in spec["invariants"] if self._available(d)]
        self.params: dict[str, dict] = {}
        self.enabled: dict[str, bool] = {d["id"]: True for d in self.inv}

    def _available(self, d: dict) -> bool:
        tags = d.get("actuators", []) + [d.get(k) for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        return all(t in self.f for t in tags) if hasattr(self, "f") else True

    @property
    def history(self) -> int:
        return self.W + self.settle + self.hold + 5

    # ------------------------------------------------------------------ raw checks
    def _col(self, X, t):
        return X[:, self.f[t]]

    def _raw(self, d: dict, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Instantaneous violation and a signed magnitude for one invariant."""
        p = self.params.get(d["id"], {})
        if d["kind"] == "actuation":
            on = np.any(np.stack([self._col(X, a) == 2 for a in d["actuators"]]), axis=0)
            flow = self._col(X, d["flow"])
            mid = p.get("mid", 0.5)
            v = (on & (flow < mid)) | (~on & (flow > mid))
            settled = _since_change(on.astype(int)) >= self.settle
            return v & settled, flow
        if d["kind"] == "balance":
            lvl = self._col(X, d["level"])
            net = sum(self._col(X, t) for t in d["inflow"]) - sum(self._col(X, t) for t in d["outflow"])
            cs = np.r_[0.0, np.cumsum(net)]
            res = np.zeros(len(X))
            if len(X) > self.W:
                dl = lvl[self.W:] - lvl[:-self.W]
                rsum = cs[self.W + 1:] - cs[1:-self.W]
                res[self.W:] = dl - (p.get("a", 0.2) * rsum + p.get("b", 0.0))
            return np.abs(res) > p.get("thr", 1e9), res
        if d["kind"] == "logic":
            a = self._col(X, d["actuator"])
            on = a == 2
            s = self._col(X, d["sensor"])
            v = (on & (s > d["high"] + d["margin"])) | (~on & (a == 1) & (s < d["low"] - d["margin"]))
            settled = _since_change(a.astype(int)) >= self.settle
            return v & settled, s
        raise ValueError(d["kind"])

    def evaluate(self, X: np.ndarray) -> np.ndarray:
        """Held violation flags (rows, n_invariants) for consecutive raw rows X."""
        out = np.zeros((len(X), len(self.inv)), dtype=bool)
        for j, d in enumerate(self.inv):
            if self.enabled[d["id"]]:
                out[:, j] = _held(self._raw(d, X)[0], self.hold)
        return out

    def violations(self, X_hist: np.ndarray) -> list[Violation]:
        """Violations active at the last row of a raw history (streaming use)."""
        flags = self.evaluate(X_hist)[-1]
        out = []
        for j, d in enumerate(self.inv):
            if flags[j]:
                _, mag = self._raw(d, X_hist)
                out.append(Violation(d["id"], d["kind"], d["evidence"], d["asset"], self._describe(d, X_hist, mag[-1])))
        return out

    def _describe(self, d, X, m) -> str:
        last = X[-1]
        if d["kind"] == "actuation":
            st = "open/on" if any(last[self.f[a]] == 2 for a in d["actuators"]) else "closed/off"
            return f"{'/'.join(d['actuators'])} {st} but {d['flow']} = {last[self.f[d['flow']]]:.2f}"
        if d["kind"] == "balance":
            return (f"{d['level']} changed {m:+.1f} mm more than the {'+'.join(d['inflow'])} - "
                    f"{'+'.join(d['outflow'])} flows explain over {self.W} s")
        st = "on/open" if last[self.f[d["actuator"]]] == 2 else "off/closed"
        return (f"{d['actuator']} {st} while {d['sensor']} = {last[self.f[d['sensor']]]:.0f} "
                f"(set points L {d['low']:.0f} / H {d['high']:.0f})")

    # ------------------------------------------------------------------ calibration
    def fit(self, X_train: np.ndarray, X_val: np.ndarray, max_fp: float = 5e-4, margin: float = 1.5) -> dict:
        report = {}
        for d in self.inv:
            if d["kind"] == "actuation":
                on = np.any(np.stack([self._col(X_train, a) == 2 for a in d["actuators"]]), axis=0)
                settled = _since_change(on.astype(int)) >= self.settle
                flow = self._col(X_train, d["flow"])
                self.params[d["id"]] = {"mid": 0.5 * float(np.quantile(flow[on & settled], 0.01))}
            elif d["kind"] == "balance":
                lvl = self._col(X_train, d["level"])
                net = sum(self._col(X_train, t) for t in d["inflow"]) - sum(self._col(X_train, t) for t in d["outflow"])
                cs = np.r_[0.0, np.cumsum(net)]
                dl = lvl[self.W:] - lvl[:-self.W]
                rsum = cs[self.W + 1:] - cs[1:-self.W]
                A = np.c_[rsum, np.ones(len(rsum))]
                (a, b), *_ = np.linalg.lstsq(A, dl, rcond=None)
                r = dl - A @ (a, b)
                self.params[d["id"]] = {"a": float(a), "b": float(b), "thr": float(np.quantile(np.abs(r), 0.999) * margin),
                                        "r2": float(1 - r.var() / dl.var())}
            self.enabled[d["id"]] = True
            fp = float(_held(self._raw(d, X_val)[0], self.hold).mean())
            self.enabled[d["id"]] = fp <= max_fp
            report[d["id"]] = {**self.params.get(d["id"], {}), "val_alarm_rate": fp, "enabled": self.enabled[d["id"]]}
        return report

    def save(self, path: Path) -> None:
        path.write_text(json.dumps({"params": self.params, "enabled": self.enabled}, indent=2))

    def load_params(self, path: Path) -> "InvariantSet":
        s = json.loads(path.read_text())
        self.params, self.enabled = s["params"], {**self.enabled, **s["enabled"]}
        return self

    @property
    def meta(self) -> list[dict]:
        return self.inv
