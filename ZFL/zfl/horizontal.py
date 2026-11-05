"""Per-zone FedAvg across SWaT sites (DESIGN.md D11, Phase 6 protocol).

FedAvg pieces copied from ../FL-WGAN-GP-GRAD-RL/FL-WGANGP/flwgan/fedavg.py (v1, unchanged logic):
each round every site starts from the global weights, trains `local_epochs` with per-step gradient
clipping, the server averages with weights = training windows; early stop on the federated
validation loss (weights = validation windows). Every site uses its own scaler; only weights cross.
"""

from __future__ import annotations

import copy

import numpy as np
import torch
from torch import nn

from gradrl.data import RobustScaler
from gradrl.k1_detector import DEVICE, K1Detector


def local_update(model: nn.Module, w: np.ndarray, cfg: dict, epochs: int, clip: float, rng,
                 prox_mu: float = 0.0) -> dict:
    """`prox_mu` > 0: FedProx proximal term mu/2 ||w - w_global||^2 (DESIGN 8.3, C5)."""
    opt = torch.optim.Adam(model.parameters(), lr=cfg["lr"])
    loss_fn = nn.MSELoss()
    x = torch.from_numpy(w).to(DEVICE)
    w0 = [p.detach().clone() for p in model.parameters()] if prox_mu else None
    model.train()
    for _ in range(epochs):
        perm = torch.as_tensor(rng.permutation(len(x)), device=DEVICE)
        for i in range(0, len(x), cfg["batch_size"]):
            xb = x[perm[i:i + cfg["batch_size"]]]
            opt.zero_grad()
            loss = loss_fn(model(xb), xb)
            if prox_mu:
                loss = loss + prox_mu / 2 * sum(((p - q) ** 2).sum() for p, q in zip(model.parameters(), w0))
            loss.backward()
            if clip:
                nn.utils.clip_grad_norm_(model.parameters(), clip)
            opt.step()
    return {k: v.detach().clone() for k, v in model.state_dict().items()}


@torch.no_grad()
def val_loss(model: nn.Module, w: np.ndarray, bs: int = 4096) -> float:
    model.eval()
    tot = 0.0
    for i in range(0, len(w), bs):
        x = torch.from_numpy(w[i:i + bs]).to(DEVICE)
        tot += float(((model(x) - x) ** 2).mean(dim=(1, 2)).sum())
    return tot / max(len(w), 1)


def fedavg(states: list[dict], weights: list[int]) -> dict:
    W = float(sum(weights))
    return {k: sum(s[k].float() * (n / W) for s, n in zip(states, weights)) for k in states[0]}


def train_federated(k1: K1Detector, clients: list[tuple[str, np.ndarray, np.ndarray]], fl: dict, seed: int,
                    personal: tuple[str, ...] = (), caps: tuple[int, ...] = ()) -> tuple[list[dict], dict]:
    """clients: (name, train windows, val windows), already sliced to the zone's tags; clients[0] is the
    target site. `personal`: parameter-name prefixes kept per site and never averaged (FedPer, e.g.
    ("out.",)); the target model ends as shared layers + clients[0]'s personal layers.
    Optional `fl` keys (DESIGN 8.3): "weights" ("windows" | "equal"), "prox_mu". `caps`: also return
    the best state within the first c rounds for each c (C1@25, C1@50). Returns (history, {c: state})."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model, cfg = k1.model, k1.cfg
    is_p = lambda k: k.startswith(personal) if personal else False  # noqa: E731
    heads = [{k: v.clone() for k, v in model.state_dict().items() if is_p(k)} for _ in clients]
    best, best_state, wait, hist = np.inf, None, 0, []
    cap_state: dict[int, dict] = {}
    wts = [1] * len(clients) if fl.get("weights") == "equal" else [len(c[1]) for c in clients]
    mu = float(fl.get("prox_mu", 0.0))
    for r in range(fl["max_rounds"]):
        g = copy.deepcopy(model.state_dict())
        states = []
        for i, (_, tr, _) in enumerate(clients):
            model.load_state_dict({**g, **heads[i]})
            states.append(local_update(model, tr, cfg, fl["local_epochs"], fl["grad_clip"], rng, mu))
            heads[i] = {k: v for k, v in states[-1].items() if is_p(k)}
        g = fedavg(states, wts)
        vl = []
        for i, (_, _, va) in enumerate(clients):
            model.load_state_dict({**g, **heads[i]})
            vl.append(val_loss(model, va))
        model.load_state_dict({**g, **heads[0]})
        fv = float(np.average(vl, weights=[len(c[2]) for c in clients]))
        hist.append({"round": r + 1, "fed_val": fv, "site_val": dict(zip([c[0] for c in clients], vl))})
        if fv < best - 1e-7:
            best, wait, best_state = fv, 0, copy.deepcopy(model.state_dict())
        else:
            wait += 1
        for c in caps:
            if r + 1 == c:
                cap_state[c] = copy.deepcopy(best_state)
        if wait >= fl["patience"]:
            break
    for c in caps:                     # stopped before the cap: the best state so far is the cap model
        cap_state.setdefault(c, copy.deepcopy(best_state))
    model.load_state_dict(best_state)
    return hist, cap_state


def site_scaler(X_train: np.ndarray, sc_cfg: dict, spans: np.ndarray | None = None) -> RobustScaler:
    if spans is None:
        spans = np.maximum(np.percentile(X_train, 99.9, 0) - np.percentile(X_train, 0.1, 0), 1.0)
    return RobustScaler.fit(X_train, spans, sc_cfg["floor_fraction_of_span"], sc_cfg["clip"])
