"""K1 - LSTM autoencoder anomaly detector with per-feature attribution.

score(window)    = mean_f( e_f / mu_f ),  e_f = mean_t (x - x_hat)^2 for feature f
                   mu_f = mean e_f on validation-normal windows, floored at 10 % of
                   the median mu so near-constant features cannot dominate.
contribution_f   = (e_f / mu_f) / sum_g (e_g / mu_g)      -> XAI culprit features
threshold        = q-quantile of validation-normal scores x margin
alarm            = k of the last n windows above threshold (persistence filter)
severity         = 1 - exp(-max(0, score/threshold - 1))  in [0, 1)
"""

from __future__ import annotations

import json
import os
from collections import deque
from pathlib import Path

import numpy as np
import torch
from torch import nn


DEVICE = torch.device(os.environ.get("ZFL_DEVICE", "cpu"))   # FL-WGAN-GP-GRAD-RLv2 Phase 8.3 (Colab GPU); cpu = v2.1


class LSTMAutoencoder(nn.Module):
    def __init__(self, n_features: int, hidden: int, latent: int):
        super().__init__()
        self.enc = nn.LSTM(n_features, hidden, batch_first=True)
        self.to_latent = nn.Linear(hidden, latent)
        self.dec = nn.LSTM(latent, hidden, batch_first=True)
        self.out = nn.Linear(hidden, n_features)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        _, (h, _) = self.enc(x)
        z = self.to_latent(h[-1])                       # (B, latent)
        z = z.unsqueeze(1).repeat(1, x.shape[1], 1)     # (B, T, latent)
        y, _ = self.dec(z)
        return self.out(y)


class K1Detector:
    """`feature_idx` selects the inputs K1 models; contributions are reported for all features."""

    def __init__(self, n_features: int, cfg: dict, feature_idx: list[int] | None = None):
        self.cfg = cfg
        self.n_features = n_features
        self.idx = np.asarray(feature_idx if feature_idx is not None else range(n_features))
        torch.manual_seed(cfg["seed"])
        self.model = LSTMAutoencoder(len(self.idx), cfg["hidden"], cfg["latent"]).to(DEVICE)
        self.mu: np.ndarray | None = None
        self.threshold: float | None = None
        self.history: dict[str, list[float]] = {"train": [], "val": []}

    # ----------------------------------------------------------------- training
    def fit(self, train_w: np.ndarray, val_w: np.ndarray, verbose: bool = True) -> "K1Detector":
        cfg = self.cfg
        rng = np.random.default_rng(cfg["seed"])
        opt = torch.optim.Adam(self.model.parameters(), lr=cfg["lr"])
        loss_fn = nn.MSELoss()
        train_w, val_w = train_w[..., self.idx], val_w[..., self.idx]
        xt = torch.from_numpy(train_w).to(DEVICE)
        best, best_state, wait = np.inf, None, 0
        for epoch in range(cfg["epochs"]):
            self.model.train()
            perm = torch.as_tensor(rng.permutation(len(xt)), device=DEVICE)
            tot = 0.0
            for i in range(0, len(perm), cfg["batch_size"]):
                b = xt[perm[i:i + cfg["batch_size"]]]
                opt.zero_grad()
                loss = loss_fn(self.model(b), b)
                loss.backward()
                opt.step()
                tot += loss.item() * len(b)
            tr = tot / len(xt)
            va = float(np.mean(self._feature_errors(val_w, sliced=True).mean(1)))
            self.history["train"].append(tr)
            self.history["val"].append(va)
            if verbose:
                print(f"  epoch {epoch + 1:02d}  train {tr:.6f}  val {va:.6f}")
            if va < best - 1e-7:
                best, wait = va, 0
                best_state = {k: v.clone() for k, v in self.model.state_dict().items()}
            else:
                wait += 1
                if wait >= cfg["patience"]:
                    break
        self.model.load_state_dict(best_state)
        return self

    def calibrate(self, val_w: np.ndarray) -> None:
        """Per-feature normalisation and threshold from validation-normal windows."""
        e = self._feature_errors(val_w[..., self.idx], sliced=True)
        mu = e.mean(0)
        self.mu = np.maximum(mu, 0.1 * np.median(mu))
        s = self.score(val_w)[0]
        self.threshold = float(np.quantile(s, self.cfg["threshold_quantile"]) * self.cfg["threshold_margin"])

    # ---------------------------------------------------------------- inference
    @torch.no_grad()
    def _feature_errors(self, w: np.ndarray, batch: int = 4096, sliced: bool = False) -> np.ndarray:
        if not sliced:
            w = w[..., self.idx]
        self.model.eval()
        out = []
        for i in range(0, len(w), batch):
            x = torch.from_numpy(np.ascontiguousarray(w[i:i + batch])).to(DEVICE)
            out.append(((self.model(x) - x) ** 2).mean(1).cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, len(self.idx)))

    def score(self, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return (score (n,), contributions (n, F))."""
        r = self._feature_errors(w) / self.mu
        s = r.mean(1)
        contrib = np.zeros((len(r), self.n_features), dtype=np.float32)
        contrib[:, self.idx] = r / np.maximum(r.sum(1, keepdims=True), 1e-12)
        return s, contrib

    def severity(self, score: np.ndarray | float) -> np.ndarray | float:
        return 1.0 - np.exp(-np.maximum(0.0, np.asarray(score) / self.threshold - 1.0))

    # -------------------------------------------------------------- persistence
    def save(self, d: Path) -> None:
        d.mkdir(parents=True, exist_ok=True)
        torch.save(self.model.state_dict(), d / "k1_lstm_ae.pt")
        meta = {"n_features": self.n_features, "feature_idx": self.idx.tolist(), "cfg": self.cfg, "mu": self.mu.tolist(),
                "threshold": self.threshold, "history": self.history}
        (d / "k1_meta.json").write_text(json.dumps(meta, indent=2))

    @classmethod
    def load(cls, d: Path) -> "K1Detector":
        meta = json.loads((d / "k1_meta.json").read_text())
        k1 = cls(meta["n_features"], meta["cfg"], meta.get("feature_idx"))
        k1.model.load_state_dict(torch.load(d / "k1_lstm_ae.pt", weights_only=True, map_location=DEVICE))
        k1.model.eval()
        k1.mu = np.asarray(meta["mu"])
        k1.threshold = float(meta["threshold"])
        k1.history = meta["history"]
        return k1


class Persistence:
    """k-of-n alarm filter over consecutive window decisions."""

    def __init__(self, k: int, n: int):
        self.k, self.buf = k, deque(maxlen=n)

    def update(self, above: bool) -> bool:
        self.buf.append(bool(above))
        return sum(self.buf) >= self.k

    def reset(self) -> None:
        self.buf.clear()


def persistent_alarms(above: np.ndarray, blocks: np.ndarray, k: int, n: int) -> np.ndarray:
    """Vectorised persistence over a sequence of windows; resets at block changes."""
    out = np.zeros(len(above), dtype=bool)
    p = Persistence(k, n)
    prev = None
    for i, (a, b) in enumerate(zip(above, blocks)):
        if b != prev:
            p.reset()
            prev = b
        out[i] = p.update(a)
    return out
