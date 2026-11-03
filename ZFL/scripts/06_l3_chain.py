"""GRAD-RL chain at L3 on M+inv (DESIGN.md D7, RQ7).

  prepare  scaler, invariants and K2-local retrained on M-based features (train-split attacks,
           alarmed windows only, as GRAD-RL 01_train_detectors.py); global K2 and the K4 PPO policy
           are copied unchanged from GRAD-RL v2.1 (PPO retraining only if the D7 KS check fails)
  evidence GRAD-RL 02_evaluate_detectors.py with K1 = M+inv -> evidence.npz for K4 training
  k4       GRAD-RL 03_train_k4.py on that evidence (PPO retrained on M-based episodes, D7)
  live     GRAD-RL 05_live_test.py on the attack-period file with K1 replaced by M+inv
           -> ZFL/results/chain_M_seed<s><run>/live/decisions.csv, incidents.jsonl

--k1-mult m scales the M+inv threshold (matched operating point, 07_chain_compare.py); runs with
m != 1 or a retrained PPO get their own artifact/result folders (suffix _m<m>, _ppo<k>), copied
from the prepared seed folder. --ppo v21 keeps the v2.1 policy, an integer k uses the policy
trained with PPO seed k in the _m<m> folder.

Usage:  python scripts/06_l3_chain.py --seed 42 --stage prepare|evidence|k4|live|all
            [--k1-mult 1.7] [--ppo v21|42] [--timesteps 1000000] [--approve-delay 10]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config  # noqa: E402

from gradrl.config import PROJECT_ROOT  # noqa: E402
from gradrl.data import build_dataset, save_scaler  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k2_local import K2Local  # noqa: E402
from gradrl.k3_graph import Topology  # noqa: E402
from gradrl.pipeline import GradRL  # noqa: E402

from zfl.l3_chain import L3Config, VerticalK1  # noqa: E402
from zfl.vertical import VerticalDetector  # noqa: E402

V21 = PROJECT_ROOT / "artifacts" / "swat"
COPIED = ["k1_lstm_ae.pt", "k1_meta.json", "k2_xgb.json", "k2_meta.json", "k4_ppo.zip"]  # k1_*: placeholder only


def prepare(cfg, art: Path, v: VerticalDetector) -> None:
    t0 = time.time()
    art.mkdir(parents=True, exist_ok=True)
    ds = build_dataset(cfg)
    save_scaler(ds.scaler, art / "scaler.joblib")
    (art / "features.json").write_text(json.dumps(ds.features))
    for f in COPIED:
        shutil.copy2(V21 / f, art / f)
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    rep = inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    inv.save(art / "invariants.json")
    topo = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml")
    kl = K2Local(ds.features, topo.feature_asset, cfg["k2"]["actuator_regex"], inv.meta, cfg["k2"])
    kl.fit_modes(ds.X[(rs == "train") & (rc == "Normal")])
    flags = inv.evaluate(ds.X)[ds.end]
    k1 = VerticalK1(v)
    sel = np.flatnonzero((ds.split == "train") & np.isin(ds.cls, ds.classes) & (ds.cls != "Normal"))
    Xf, ys = [], []
    for idx, w in ds.chunks(sel):
        r, ct = k1.score(w)
        keep = (r > 1.0) | flags[idx].any(1)
        if keep.any():
            f_, _ = kl.featurize(ct[keep], r[keep], flags[idx][keep], ds.X[ds.end[idx][keep]], w[keep])
            Xf.append(f_)
            ys.append(ds.cls[idx][keep])
    Xf, ys = np.concatenate(Xf), np.concatenate(ys)
    kl.fit(Xf, ys)
    kl.save(art)
    summary = {"invariants_enabled": int(sum(inv.enabled.values())), "invariants": rep,
               "k2_local": {"train_windows": int(len(ys)), "classes": kl.classes,
                            "per_class": {c: int((ys == c).sum()) for c in kl.classes}},
               "copied_from_v2.1": COPIED}
    (art / "train_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(f"[prepare] K2-local on {len(ys)} alarmed attack windows, classes {kl.classes} ({time.time() - t0:.0f}s)",
          flush=True)


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, PROJECT_ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def evidence(cfg, k1: VerticalK1) -> None:
    mod = _script("02_evaluate_detectors")
    mod.load_config = lambda _: cfg
    mod.K1Detector = type("K1", (), {"load": staticmethod(lambda _: k1)})
    mod.main("swat", None)


def train_k4(cfg, ppo_seed: int, timesteps: int) -> None:
    # own folder per PPO seed: 03_train_k4 always writes k4_ppo.zip / k4.json, so parallel seeds collide
    mod = _script("03_train_k4")
    art, res = cfg.artifacts_dir, cfg.results_dir
    tmp = art / f"_k4_s{ppo_seed}"
    tmp.mkdir(exist_ok=True)
    shutil.copy2(art / "evidence.npz", tmp / "evidence.npz")
    c = L3Config(cfg, tmp, tmp)
    c["k4"]["seed"] = ppo_seed
    mod.load_config = lambda _: c
    mod.main("swat", timesteps, 10)
    shutil.copy2(tmp / "k4_ppo.zip", art / f"k4_ppo_s{ppo_seed}.zip")
    shutil.copy2(tmp / "k4.json", res / f"k4_s{ppo_seed}.json")
    shutil.rmtree(tmp)


def live(cfg, k1: VerticalK1, approve_delay: int) -> None:
    mod = _script("05_live_test")

    def make(c):
        g = GradRL(c)
        g.k1 = k1
        return g
    mod.load_config, mod.GradRL = (lambda _: cfg), make
    mod.main("swat", "attack", approve_delay)


def run_folder(art0: Path, mult: float, ppo: str) -> tuple[Path, str]:
    """Artifact folder and result suffix of a run; created from the prepared folder on first use."""
    suffix = (f"_m{mult:g}" if mult != 1.0 else "") + (f"_ppo{ppo}" if ppo != "v21" else "")
    if not suffix:
        return art0, ""
    art = art0.with_name(art0.name + suffix)
    if not art.exists():
        src = art0.with_name(art0.name + f"_m{mult:g}") if ppo != "v21" else art0
        shutil.copytree(src, art, ignore=shutil.ignore_patterns("k4_ppo_s*.zip"))
        if ppo != "v21":
            shutil.copy2(src / f"k4_ppo_s{ppo}.zip", art / "k4_ppo.zip")
    return art, suffix


def main(seed: int, stage: str, approve_delay: int, mult: float, ppo: str, timesteps: int) -> None:
    base = grad_rl_config(load_zone_config("swat"))
    art0 = ZFL_ROOT / "artifacts" / "L3" / f"seed{seed}"
    v = VerticalDetector.load(ZFL_ROOT / "artifacts" / "M" / f"seed{seed}")
    k1 = VerticalK1(v)
    k1.threshold = mult
    if stage in ("prepare", "all"):
        prepare(L3Config(base, art0, ZFL_ROOT / "results" / f"chain_M_seed{seed}"), art0, v)
    # evidence and PPO training live in the _m<m> folder; live runs in their own (_m<m>[_ppo<k>])
    art_m, suf_m = run_folder(art0, mult, "v21")
    cfg_m = L3Config(base, art_m, ZFL_ROOT / "results" / f"chain_M_seed{seed}{suf_m}")
    if stage in ("evidence", "all"):
        evidence(cfg_m, k1)
    if stage == "k4":
        train_k4(cfg_m, int(ppo), timesteps)
    if stage in ("live", "all"):
        art, suf = run_folder(art0, mult, ppo)
        live(L3Config(base, art, ZFL_ROOT / "results" / f"chain_M_seed{seed}{suf}"), k1, approve_delay)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--stage", default="all", choices=["prepare", "evidence", "k4", "live", "all"])
    ap.add_argument("--approve-delay", type=int, default=10)
    ap.add_argument("--k1-mult", type=float, default=1.0)
    ap.add_argument("--ppo", default="v21", help="v21, or the PPO seed trained with --stage k4")
    ap.add_argument("--timesteps", type=int, default=1_000_000)
    a = ap.parse_args()
    main(a.seed, a.stage, a.approve_delay, a.k1_mult, a.ppo, a.timesteps)
