"""Transformer autoencoder variants for the encoder-family robustness check (DESIGN.md 14).

The Transformer AE has the same interface as the GRAD-RL LSTM-AE, so everything around it (scoring,
thresholds, invariants, fusion F, evaluation) is reused unchanged:

  input  Linear(n_tags -> d_model) + learned positional embedding (T steps)
  enc    1 pre-norm Transformer encoder layer, 2 heads, feed-forward 2 x d_model, dropout 0.1, GELU
  latent mean over time -> Linear(d_model -> latent)        (h_z, the conduit embedding of D2)
  dec    Linear(latent -> d_model) repeated over T + second positional embedding,
         1 Transformer encoder layer of the same shape, Linear(d_model -> n_tags)

d_model takes the LSTM "hidden" size of the config (zones 32, central 64) and latent the LSTM latent
(zones 8, central 16). Dropout is active in training only (model.eval() at scoring, as in K1).
The GRAD-RL package is not modified: the detectors below subclass it and swap the model.
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn

from gradrl.k1_detector import DEVICE, K1Detector

from zfl.vertical import Fusion, VerticalDetector, VerticalModel

WINDOW = 20      # 20 s at 1 Hz (DESIGN 0)
HEADS = 2
DROPOUT = 0.1


def _layer(d_model: int) -> nn.TransformerEncoderLayer:
    return nn.TransformerEncoderLayer(d_model, HEADS, dim_feedforward=2 * d_model, dropout=DROPOUT,
                                      activation="gelu", batch_first=True, norm_first=True)


class TransformerAE(nn.Module):
    def __init__(self, n_features: int, hidden: int, latent: int, window: int = WINDOW):
        super().__init__()
        self.inp = nn.Linear(n_features, hidden)
        self.pos_enc = nn.Parameter(torch.zeros(1, window, hidden))
        self.enc = nn.TransformerEncoder(_layer(hidden), 1, enable_nested_tensor=False)
        self.to_latent = nn.Linear(hidden, latent)
        self.from_latent = nn.Linear(latent, hidden)
        self.pos_dec = nn.Parameter(torch.zeros(1, window, hidden))
        self.dec = nn.TransformerEncoder(_layer(hidden), 1, enable_nested_tensor=False)
        self.out = nn.Linear(hidden, n_features)
        nn.init.normal_(self.pos_enc, std=0.02)
        nn.init.normal_(self.pos_dec, std=0.02)

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        T = x.shape[1]
        h = self.enc(self.inp(x) + self.pos_enc[:, :T])
        return self.to_latent(h.mean(1))                               # (B, latent)

    def decode(self, z: torch.Tensor, T: int) -> torch.Tensor:
        y = self.from_latent(z).unsqueeze(1).repeat(1, T, 1) + self.pos_dec[:, :T]
        return self.out(self.dec(y))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.decode(self.encode(x), x.shape[1])


class ZoneTAE(TransformerAE):
    """Zone model for split learning: returns (reconstruction, h_z) like vertical.ZoneAE."""

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        z = self.encode(x)
        return self.decode(z, x.shape[1]), z


class K1DetectorT(K1Detector):
    """GRAD-RL K1 with the LSTM-AE replaced by the Transformer AE (B0-T, B1-T)."""

    def __init__(self, n_features: int, cfg: dict, feature_idx: list[int] | None = None):
        super().__init__(n_features, cfg, feature_idx)
        torch.manual_seed(cfg["seed"])
        self.model = TransformerAE(len(self.idx), cfg["hidden"], cfg["latent"]).to(DEVICE)


class VerticalModelT(VerticalModel):
    def __init__(self, zone_idx: list[np.ndarray], hidden: int, latent: int, f_hidden: int):
        nn.Module.__init__(self)
        self.zone_idx = [torch.as_tensor(i, dtype=torch.long) for i in zone_idx]
        self.aes = nn.ModuleList(ZoneTAE(len(i), hidden, latent) for i in zone_idx)
        self.fusion = Fusion([len(i) for i in zone_idx], latent, f_hidden)


class VerticalDetectorT(VerticalDetector):
    """Split-learning model M with Transformer zone encoders (M-T); F is unchanged."""

    def __init__(self, n_features: int, zones: dict[str, list[int]], cfg: dict, frozen: bool = False):
        super().__init__(n_features, zones, cfg, frozen)
        torch.manual_seed(cfg["seed"])
        self.model = VerticalModelT([np.asarray(zones[z]) for z in self.names], cfg["hidden"], cfg["latent"],
                                    cfg.get("fusion_hidden", 64))
        self.fit_lengths: list[int] = []      # epochs run per fit() call (first = initial training)

    def fit(self, train_w, val_w, epochs=None, verbose=False):
        n0 = len(self.history["val"])
        out = super().fit(train_w, val_w, epochs=epochs, verbose=verbose)
        self.fit_lengths.append(len(self.history["val"]) - n0)
        return out


def training_failed(val_history: list[float]) -> bool:
    """DESIGN 14.1 fallback trigger: NaN, or validation loss never below its epoch-1 value."""
    v = np.asarray(val_history, dtype=float)
    if len(v) == 0 or not np.all(np.isfinite(v)):
        return True
    return len(v) > 1 and v[1:].min() >= v[0]      # a 1-epoch run (smoke) cannot be judged
