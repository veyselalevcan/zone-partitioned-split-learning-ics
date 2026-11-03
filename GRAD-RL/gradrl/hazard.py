"""Normalised hazard index from process variables.

h_v = max((x - m)/(high - m), (m - x)/(m - low)),  m = normal-train median of v
h   = max_v h_v  (0 at normal operation, 1 at a safety limit)

Variables listed in `exclude` (e.g. the sensors an attacker spoofs) are skipped,
because their recorded values do not describe the physical state.
"""

from __future__ import annotations

import numpy as np


class HazardIndex:
    def __init__(self, spec: dict, features: list[str], medians: np.ndarray):
        self.vars = []
        for name, lim in spec.items():
            if name in features:
                i = features.index(name)
                self.vars.append((name, i, float(medians[i]), lim.get("low"), lim.get("high")))

    def per_var(self, x: np.ndarray) -> dict[str, np.ndarray]:
        x = np.atleast_2d(x)
        out = {}
        for name, i, m, lo, hi in self.vars:
            h = np.zeros(len(x))
            if hi is not None:
                h = np.maximum(h, (x[:, i] - m) / (hi - m))
            if lo is not None:
                h = np.maximum(h, (m - x[:, i]) / (m - lo))
            out[name] = h
        return out

    def __call__(self, x: np.ndarray, exclude: set[str] | None = None) -> np.ndarray:
        pv = {k: v for k, v in self.per_var(x).items() if not exclude or k not in exclude}
        if not pv:
            return np.zeros(len(np.atleast_2d(x)))
        return np.max(np.stack(list(pv.values())), axis=0)
