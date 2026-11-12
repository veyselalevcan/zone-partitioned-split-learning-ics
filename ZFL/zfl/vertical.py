"""M: vertical FL with masked-zone prediction (DESIGN.md D2, D3, D5, D8).

Each zone z runs an LSTM-AE on its own tags (hidden 32, latent 8, as B1). Its latent h_z is the
embedding sent over the conduit. The L3 fusion model F predicts zone z's tags at the last time step
from the embeddings of the other zones: slot z is replaced by a learned "missing" token, and during
training every other slot is also dropped with p = 0.15 (D8).

  split learning (M):       loss = mean_z AE_z + mean_z pred_z, gradients reach the zone encoders
  frozen encoders (M-frozen): zone AEs fixed (the maintained B1 models), only F is trained

Scores, each normalised per tag by its validation mean (floored at 10 % of the zone median, as K1):
  s_z  local reconstruction error of zone z           (computed in the zone)
  c_z  error of predicting zone z from the others     (computed at L3, the cross-zone evidence)
Ratios are score / threshold (q 0.999 x 1.10 on validation + recalibration normal). Two plant
aggregations (DESIGN 5.5): max over the 2Z ratios (D5), and max(local tag-mean, cross tag-mean).
Training runs in one process; nothing but h_z (and the scores) would cross the conduit.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from gradrl.k1_detector import LSTMAutoencoder


class ZoneAE(LSTMAutoencoder):
    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        _, (h, _) = self.enc(x)
        z = self.to_latent(h[-1])
        y, _ = self.dec(z.unsqueeze(1).repeat(1, x.shape[1], 1))
        return self.out(y), z


class Fusion(nn.Module):
    def __init__(self, sizes: list[int], d: int, hidden: int):
        super().__init__()
        self.missing = nn.Parameter(torch.zeros(len(sizes), d))
        self.trunk = nn.Sequential(nn.Linear(len(sizes) * d, hidden), nn.ReLU(), nn.Linear(hidden, hidden), nn.ReLU())
        self.heads = nn.ModuleList(nn.Linear(hidden, n) for n in sizes)

    def forward(self, h: list[torch.Tensor], drop: float = 0.0, absent: tuple[int, ...] = ()) -> list[torch.Tensor]:
        """Prediction of every zone's last-step tags with that zone masked; `absent` zones are offline (D8)."""
        H = torch.stack(h, 1)                                     # (B, Z, d)
        B, Z, _ = H.shape
        keep = torch.ones(B, Z, 1, device=H.device)
        if drop > 0:
            keep = (torch.rand(B, Z, 1, device=H.device) >= drop).float()
        keep[:, list(absent)] = 0.0
        out = []
        for z in range(Z):
            k = keep.clone()
            k[:, z] = 0.0
            x = k * H + (1 - k) * self.missing.unsqueeze(0)
            out.append(self.heads[z](self.trunk(x.reshape(B, -1))))
        return out


class VerticalModel(nn.Module):
    def __init__(self, zone_idx: list[np.ndarray], hidden: int, latent: int, f_hidden: int):
        super().__init__()
        self.zone_idx = [torch.as_tensor(i, dtype=torch.long) for i in zone_idx]
        self.aes = nn.ModuleList(ZoneAE(len(i), hidden, latent) for i in zone_idx)
        self.fusion = Fusion([len(i) for i in zone_idx], latent, f_hidden)

    def forward(self, x: torch.Tensor, drop: float = 0.0, absent: tuple[int, ...] = (), noise=None):
        """`noise`: per-zone std of Gaussian noise added to h_z before it crosses the conduit (D10)."""
        xs = [x[..., i] for i in self.zone_idx]
        rec, h = zip(*(ae(xz) for ae, xz in zip(self.aes, xs)))
        h = list(h)
        if noise is not None:
            h = [hz + float(s) * torch.randn_like(hz) for hz, s in zip(h, noise)]
        return xs, list(rec), self.fusion(h, drop, absent)


class VerticalDetector:
    def __init__(self, n_features: int, zones: dict[str, list[int]], cfg: dict, frozen: bool = False):
        self.n_features, self.zones, self.cfg, self.frozen = n_features, zones, cfg, frozen
        self.names = list(zones)
        torch.manual_seed(cfg["seed"])
        self.model = VerticalModel([np.asarray(zones[z]) for z in self.names], cfg["hidden"], cfg["latent"],
                                   cfg.get("fusion_hidden", 64))
        self.mu_s = self.mu_c = None
        self.thr = None                 # (2Z,) thresholds of s_z then c_z
        self.thr_mean = None            # (2,) local / cross tag-mean thresholds
        self.history: dict[str, list[float]] = {"train": [], "val": []}
        self.absent: tuple[int, ...] = ()   # offline zones at inference (D8)
        self.noise = None                   # per-zone conduit noise std at inference (D10)

    def load_zone_aes(self, state_dicts: list[dict]) -> None:
        """Start from given zone AEs (M-frozen: the maintained B1 models)."""
        for ae, sd in zip(self.model.aes, state_dicts):
            ae.load_state_dict(sd)

    def _params(self):
        if self.frozen:
            for p in self.model.aes.parameters():
                p.requires_grad_(False)
            return self.model.fusion.parameters()
        return self.model.parameters()

    def _loss(self, x: torch.Tensor, drop: float) -> tuple[torch.Tensor, torch.Tensor]:
        xs, rec, pred = self.model(x, drop)
        ae = torch.stack([((r - xz) ** 2).mean() for r, xz in zip(rec, xs)]).mean()
        pr = torch.stack([((p - xz[:, -1]) ** 2).mean() for p, xz in zip(pred, xs)]).mean()
        return ae, pr

    # ----------------------------------------------------------------- training
    def fit(self, train_w: np.ndarray, val_w: np.ndarray, epochs: int | None = None, verbose: bool = False):
        cfg = self.cfg
        rng = np.random.default_rng(cfg["seed"])
        opt = torch.optim.Adam(self._params(), lr=cfg["lr"])
        xt, xv = torch.from_numpy(train_w), torch.from_numpy(val_w)
        best, best_state, wait = np.inf, None, 0
        for epoch in range(epochs or cfg["epochs"]):
            self.model.train()
            if self.frozen:
                self.model.aes.eval()
            perm = rng.permutation(len(xt))
            tot = 0.0
            for i in range(0, len(perm), cfg["batch_size"]):
                b = xt[perm[i:i + cfg["batch_size"]]]
                opt.zero_grad()
                ae, pr = self._loss(b, cfg.get("zone_dropout", 0.15))
                loss = pr if self.frozen else ae + cfg.get("pred_weight", 1.0) * pr
                loss.backward()
                opt.step()
                tot += loss.item() * len(b)
            va = self._val_loss(xv)
            self.history["train"].append(tot / len(xt))
            self.history["val"].append(va)
            if verbose:
                print(f"  epoch {epoch + 1:02d}  train {tot / len(xt):.6f}  val {va:.6f}", flush=True)
            if va < best - 1e-7:
                best, wait = va, 0
                best_state = {k: v.clone() for k, v in self.model.state_dict().items()}
            else:
                wait += 1
                if wait >= cfg["patience"]:
                    break
        self.model.load_state_dict(best_state)
        return self

    @torch.no_grad()
    def _val_loss(self, xv: torch.Tensor, batch: int = 4096) -> float:
        self.model.eval()
        tot = 0.0
        for i in range(0, len(xv), batch):
            ae, pr = self._loss(xv[i:i + batch], 0.0)
            tot += float(pr if self.frozen else ae + self.cfg.get("pred_weight", 1.0) * pr) * len(xv[i:i + batch])
        return tot / len(xv)

    # ---------------------------------------------------------------- inference
    @torch.no_grad()
    def tag_errors(self, w: np.ndarray, batch: int = 4096) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """Per-zone per-tag errors: local (mean over time) and cross (last step)."""
        self.model.eval()
        loc, crs = [[] for _ in self.names], [[] for _ in self.names]
        for i in range(0, len(w), batch):
            xs, rec, pred = self.model(torch.from_numpy(w[i:i + batch]), absent=self.absent, noise=self.noise)
            for z in range(len(self.names)):
                loc[z].append(((rec[z] - xs[z]) ** 2).mean(1).numpy())
                crs[z].append(((pred[z] - xs[z][:, -1]) ** 2).numpy())
        return [np.concatenate(a) for a in loc], [np.concatenate(a) for a in crs]

    @torch.no_grad()
    def embeddings(self, w: np.ndarray, batch: int = 4096) -> list[np.ndarray]:
        """h_z of every zone, as sent over the conduit (without noise)."""
        self.model.eval()
        out = [[] for _ in self.names]
        for i in range(0, len(w), batch):
            x = torch.from_numpy(w[i:i + batch])
            for z, (ae, idx) in enumerate(zip(self.model.aes, self.model.zone_idx)):
                out[z].append(ae(x[..., idx])[1].numpy())
        return [np.concatenate(a) for a in out]

    @staticmethod
    def _mu(e: np.ndarray) -> np.ndarray:
        mu = e.mean(0)
        return np.maximum(mu, 0.1 * np.median(mu))

    def _raw(self, w: np.ndarray):
        loc, crs = self.tag_errors(w)
        rl = [e / m for e, m in zip(loc, self.mu_s)]
        rc = [e / m for e, m in zip(crs, self.mu_c)]
        S = np.stack([r.mean(1) for r in rl] + [r.mean(1) for r in rc], 1)               # (n, 2Z)
        mean = np.stack([np.concatenate(rl, 1).mean(1), np.concatenate(rc, 1).mean(1)], 1)  # (n, 2)
        return S, mean, rl, rc

    def calibrate(self, cal_w: np.ndarray) -> None:
        loc, crs = self.tag_errors(cal_w)
        self.mu_s, self.mu_c = [self._mu(e) for e in loc], [self._mu(e) for e in crs]
        S, mean, _, _ = self._raw(cal_w)
        q, m = self.cfg["threshold_quantile"], self.cfg["threshold_margin"]
        self.thr = np.quantile(S, q, axis=0) * m
        self.thr_mean = np.quantile(mean, q, axis=0) * m

    def score(self, w: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return zone ratios (n, 2Z), tag-mean ratios (n, 2) and the top culprit feature (n,)."""
        S, mean, rl, rc = self._raw(w)
        R = S / self.thr
        j = R.argmax(1)
        Z = len(self.names)
        top = np.zeros(len(w), np.int16)
        for k in range(2 * Z):
            sel = j == k
            if sel.any():
                r = (rl if k < Z else rc)[k % Z][sel]
                top[sel] = np.asarray(self.zones[self.names[k % Z]])[r.argmax(1)]
        return R.astype(np.float32), (mean / self.thr_mean).astype(np.float32), top

    # -------------------------------------------------------------- persistence
    def save(self, d: Path) -> None:
        d.mkdir(parents=True, exist_ok=True)
        torch.save(self.model.state_dict(), d / "vertical.pt")
        meta = {"n_features": self.n_features, "zones": self.zones, "cfg": self.cfg, "frozen": self.frozen,
                "mu_s": [m.tolist() for m in self.mu_s], "mu_c": [m.tolist() for m in self.mu_c],
                "thr": self.thr.tolist(), "thr_mean": self.thr_mean.tolist(), "history": self.history}
        (d / "vertical_meta.json").write_text(json.dumps(meta, indent=1))

    @classmethod
    def load(cls, d: Path) -> "VerticalDetector":
        meta = json.loads((d / "vertical_meta.json").read_text())
        v = cls(meta["n_features"], meta["zones"], meta["cfg"], meta["frozen"])
        v.model.load_state_dict(torch.load(d / "vertical.pt", weights_only=True))
        v.mu_s, v.mu_c = [np.asarray(m) for m in meta["mu_s"]], [np.asarray(m) for m in meta["mu_c"]]
        v.thr, v.thr_mean = np.asarray(meta["thr"]), np.asarray(meta["thr_mean"])
        v.history = meta["history"]
        return v


def train_vertical(ds, zones: dict[str, list[int]], cfg: dict, stride: int, frozen: bool = False,
                   zone_states: list[dict] | None = None, verbose: bool = False,
                   det_cls: type | None = None) -> VerticalDetector:
    """Train on train normal, early stop on val normal, then maintenance as train_k1 (D6).

    det_cls: detector class (default VerticalDetector; zfl.transformer.VerticalDetectorT for DESIGN 14)."""
    v = (det_cls or VerticalDetector)(len(ds.features), zones, cfg, frozen)
    if zone_states is not None:
        v.load_zone_aes(zone_states)
    trn = np.flatnonzero(ds.mask("train", normal=True))
    val = np.flatnonzero(ds.mask("val", normal=True))
    rc = np.flatnonzero(ds.mask("recal", normal=True))
    v.fit(ds.windows(trn[::stride]), ds.windows(val[::stride]), verbose=verbose)
    if len(rc):
        mix = np.concatenate([trn[::stride * 4], rc[::max(1, stride // 2)]])
        v.fit(ds.windows(mix), ds.windows(np.concatenate([val[::stride], rc[::stride]])),
              epochs=cfg["recal_epochs"], verbose=verbose)
    cal = np.concatenate([val, rc])
    v.calibrate(ds.windows(cal))
    return v


def vertical_scores(ds, v: VerticalDetector, chunk: int = 20000):
    n = len(ds.end)
    R = np.zeros((n, 2 * len(v.names)), np.float32)
    M = np.zeros((n, 2), np.float32)
    top = np.zeros(n, np.int16)
    for i in range(0, n, chunk):
        R[i:i + chunk], M[i:i + chunk], top[i:i + chunk] = v.score(ds.windows(np.arange(i, min(n, i + chunk))))
    return R, M, top
