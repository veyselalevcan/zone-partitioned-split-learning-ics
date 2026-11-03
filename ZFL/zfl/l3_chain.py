"""GRAD-RL v2.1 chain at L3 on the vertical detector M+inv (DESIGN.md D7).

The chain (invariants -> K2-local -> K3 -> rules -> K4 -> gate -> incident manager) is reused
unchanged. Only K1 is replaced by `VerticalK1`, which exposes the K1 interface
(`score(w) -> (score, contributions)`, `threshold`) on top of the vertical model:

  score          plant ratio = max over the 2Z zone ratios (s_z local, c_z cross-zone), threshold 1.0
  contributions  per tag, max(local ratio, cross ratio) of its zone, normalised to sum 1; this is what
                 the zones' XAI would send on demand when L3 raises an incident

Artifacts of the chain live in ZFL/artifacts/L3/seed<s>/ (same file names as GRAD-RL).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from gradrl.config import Config

from .vertical import VerticalDetector


class VerticalK1:
    def __init__(self, v: VerticalDetector):
        self.v = v
        self.threshold = 1.0

    def score(self, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        S, _, rl, rc = self.v._raw(w)
        R = S / self.v.thr
        Z = len(self.v.names)
        contrib = np.zeros((len(w), self.v.n_features), np.float32)
        for z, name in enumerate(self.v.names):
            idx = np.asarray(self.v.zones[name])
            contrib[:, idx] = np.maximum(rl[z] / self.v.thr[z], rc[z] / self.v.thr[Z + z])
        contrib /= np.maximum(contrib.sum(1, keepdims=True), 1e-12)
        return R.max(1), contrib


class L3Config(Config):
    """GRAD-RL config whose artifacts and results live under ZFL."""

    def __init__(self, base: Config, artifacts: Path, results: Path):
        super().__init__(base.raw, base.path)
        self._art, self._res = artifacts, results

    @property
    def artifacts_dir(self) -> Path:
        self._art.mkdir(parents=True, exist_ok=True)
        return self._art

    @property
    def results_dir(self) -> Path:
        self._res.mkdir(parents=True, exist_ok=True)
        return self._res
