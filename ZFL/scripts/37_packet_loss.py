"""Conduit packet loss and compute cost (DESIGN.md 16.D), saved Split-Fusion+Inv models, no retraining.

Loss: every zone message (embedding, score, alarm bit, invariant flags, raw conduit signals) is lost per window
independently with probability q (numpy seed 2000 + seed). A lost zone is offline for that window only: the
fusion uses its learned missing token (D8, `absent`), its local and cross terms are 0, and every invariant that
needs a tag of that zone is 0. Thresholds are not recalibrated (a transient loss). Evaluated at the stored
1 FA/h multiplier of the full model (P0); attacks detected, FA/h, on_share and the per-attack change.

Compute: single-thread CPU time per window (median of 1,000 calls, batch 1) for one zone autoencoder + encoder,
the fusion F and the central LSTM autoencoder; parameter counts; process peak working set.

Usage:  python scripts/37_packet_loss.py --seed 42         -> results/packet_loss_seed42.json
        python scripts/37_packet_loss.py --compute         -> results/compute_cost.json
        python scripts/37_packet_loss.py --summary         -> results/packet_loss_summary.{md,json}
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition, zone_of  # noqa: E402

from gradrl.data import build_dataset, load_swat_attacks  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import K1Detector  # noqa: E402
from gradrl.k3_graph import Topology  # noqa: E402
from zfl.baselines import evaluate, k1_inputs  # noqa: E402
from zfl.vertical import VerticalDetector  # noqa: E402

SEEDS = (42, 43, 44, 45, 46)
QS = (0.01, 0.05, 0.10)
RES = ZFL_ROOT / "results"
ART = ZFL_ROOT / "artifacts"


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def setup():
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    zones = {z: [ds.features.index(f) for f in tags] for z, tags in zone_tags.items()}
    return zcfg, cfg, ds, zones


def run(seed: int) -> None:
    t0 = time.time()
    zcfg, cfg, ds, zones = setup()
    names = list(zones)
    Z = len(names)
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    asset_of_f = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml").feature_asset
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    flags = inv.evaluate(ds.X)[ds.end]
    inv_zones = []
    for d in inv.inv:
        tags = d.get("actuators", []) + [d[k] for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        inv_zones.append({zone_of_f[t] for t in tags})
    attacks = load_swat_attacks(cfg)
    pers = cfg["k1"]["persistence"]
    dz = names + names
    # every window is scored: windows left at 0 break the persistence filter at split boundaries
    # (scoring only val/recal/test/attack rows changed one detection in seeds 44 and 45)
    rows = np.arange(len(ds.end))
    v = VerticalDetector.load(ART / "M" / f"seed{seed}")

    def score_rows(idx: np.ndarray, absent: tuple[int, ...]):
        v.absent = absent
        R = np.zeros((len(idx), 2 * Z), np.float32)
        top = np.zeros(len(idx), np.int16)
        for i in range(0, len(idx), 20000):
            sl = idx[i:i + 20000]
            R[i:i + len(sl)], _, top[i:i + len(sl)] = v.score(ds.windows(sl))
        v.absent = ()
        return R, top

    R0 = np.zeros((len(ds.end), 2 * Z), np.float32)
    top0 = np.zeros(len(ds.end), np.int16)
    R0[rows], top0[rows] = score_rows(rows, ())
    full = evaluate(ds, R0, top0, dz, flags, zone_of_f, asset_of_f, attacks, pers)
    stored = json.loads((RES / f"vertical_seed{seed}.json").read_text(encoding="utf-8"))["variants"]["M+inv"]["at_1.0"]
    assert full["at_1.0"]["detected"] == stored["detected"], (full["at_1.0"]["detected"], stored["detected"])
    m1 = full["at_1.0"]["m"]

    def at_m(res):
        c = next(c for c in res["curve"] if abs(c["m"] - m1) < 1e-9)
        return {"detected": len(c["detected_ids"]), "detected_ids": sorted(c["detected_ids"]),
                "fa_per_hour": c["fa_per_hour"], "on_share": c.get("on_share")}

    out = {"seed": seed, "m_1fa": m1, "q0": at_m(full), "loss": {}}
    log(f"seed {seed}: full M+inv {out['q0']['detected']} at m {m1:.3f}, FA/h {out['q0']['fa_per_hour']:.2f}", t0)
    rng = np.random.default_rng(2000 + seed)
    for q in QS:
        lost = rng.random((len(ds.end), Z)) < q
        lost[~np.isin(np.arange(len(ds.end)), rows)] = False
        R, top, fl = R0.copy(), top0.copy(), flags.copy()
        keys = lost[rows] @ (1 << np.arange(Z))
        for key in np.unique(keys):
            if key == 0:
                continue
            ab = tuple(z for z in range(Z) if key >> z & 1)
            idx = rows[keys == key]
            R[idx], top[idx] = score_rows(idx, ab)
            for z in ab:
                R[np.ix_(idx, [z, Z + z])] = 0.0
                fl[np.ix_(idx, [names[z] in s for s in inv_zones])] = False
        r = at_m(evaluate(ds, R, top, dz, fl, zone_of_f, asset_of_f, attacks, pers))
        r["share_windows_with_loss"] = float(lost[rows].any(1).mean())
        out["loss"][str(q)] = r
        log(f"q {q}: {r['detected']} detected, FA/h {r['fa_per_hour']:.2f}, lost {sorted(set(out['q0']['detected_ids']) - set(r['detected_ids']))}", t0)
    (RES / f"packet_loss_seed{seed}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def compute() -> None:
    import psutil
    torch.set_num_threads(1)
    zcfg, cfg, ds, zones = setup()
    v = VerticalDetector.load(ART / "M" / "seed42")
    b0 = K1Detector.load(ART / "B0" / "seed42" / "central")
    w = torch.from_numpy(ds.windows(np.flatnonzero(ds.mask("val", normal=True))[:1000]))
    m = v.model.eval()
    b0.model.eval()

    def timeit(fn) -> float:
        ts = []
        with torch.no_grad():
            for i in range(len(w)):
                t = time.perf_counter()
                fn(w[i:i + 1])
                ts.append(time.perf_counter() - t)
        return float(np.median(ts) * 1e3)

    out = {"threads": 1, "zones": {}}
    for z, (ae, idx) in enumerate(zip(m.aes, m.zone_idx)):
        out["zones"][v.names[z]] = {"params": int(sum(p.numel() for p in ae.parameters())),
                                    "ms_per_window": timeit(lambda x: ae(x[..., idx]))}
    with torch.no_grad():
        hs = [ae(w[:1][..., idx])[1] for ae, idx in zip(m.aes, m.zone_idx)]
    out["fusion"] = {"params": int(sum(p.numel() for p in m.fusion.parameters())),
                     "ms_per_window": timeit(lambda x: m.fusion(hs))}
    bidx = torch.as_tensor(b0.idx, dtype=torch.long)
    out["central"] = {"params": int(sum(p.numel() for p in b0.model.parameters())),
                      "ms_per_window": timeit(lambda x: b0.model(x[..., bidx]))}
    out["peak_working_set_mb"] = float(getattr(psutil.Process().memory_info(), "peak_wset", 0) / 2 ** 20)
    (RES / "compute_cost.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def signflip(d: np.ndarray) -> float:
    nz = np.abs(d[d != 0])
    if not len(nz):
        return 1.0
    tot = np.array(list(itertools.product((1, -1), repeat=len(nz)))) @ nz if len(nz) <= 20 else \
        np.random.default_rng(0).choice((1, -1), (100000, len(nz))) @ nz
    return float((np.abs(tot) >= abs(d.sum()) - 1e-9).mean())


def summary() -> None:
    R = {s: json.loads((RES / f"packet_loss_seed{s}.json").read_text(encoding="utf-8")) for s in SEEDS}
    scored = sorted(p["attack"] for p in json.loads((RES / "baselines_seed42.json").read_text(encoding="utf-8"))
                    ["variants"]["B0"]["per_attack"])

    def pa(get):
        return np.array([np.mean([a in get(R[s]) for s in SEEDS]) for a in scored])

    base = pa(lambda r: set(r["q0"]["detected_ids"]))
    L = ["# Conduit packet loss, Split-Fusion+Inv at the 1 FA/h multiplier of the full model (DESIGN 16.D)", "",
         "| loss q | windows with a lost zone | detected (of 36) | change [attacks with d != 0, p] | FA/h | on |",
         "|---|---|---|---|---|---|",
         f"| 0 | 0 | {np.mean([R[s]['q0']['detected'] for s in SEEDS]):.1f} | - | "
         f"{np.mean([R[s]['q0']['fa_per_hour'] for s in SEEDS]):.2f} | {np.mean([R[s]['q0']['on_share'] or 0 for s in SEEDS]):.3f} |"]
    out = {"q0": {}, "loss": {}}
    for q in QS:
        k = str(q)
        d = pa(lambda r: set(r["loss"][k]["detected_ids"])) - base
        out["loss"][k] = {"detected": float(np.mean([R[s]["loss"][k]["detected"] for s in SEEDS])), "diff": float(d.sum()),
                          "p": signflip(d), "fa_per_hour": float(np.mean([R[s]["loss"][k]["fa_per_hour"] for s in SEEDS]))}
        L.append(f"| {q} | {np.mean([R[s]['loss'][k]['share_windows_with_loss'] for s in SEEDS]):.3f} | "
                 f"{out['loss'][k]['detected']:.1f} | {d.sum():+.1f} [{int((d != 0).sum())}, p = {out['loss'][k]['p']:.3f}] | "
                 f"{out['loss'][k]['fa_per_hour']:.2f} | {np.mean([R[s]['loss'][k]['on_share'] or 0 for s in SEEDS]):.3f} |")
    (RES / "packet_loss_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (RES / "packet_loss_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--compute", action="store_true")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    if a.compute:
        compute()
    elif a.summary:
        summary()
    else:
        run(a.seed)
