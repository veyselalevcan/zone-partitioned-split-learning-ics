"""Phase 8.5 (DESIGN 10): communication cost of B0 / B1 / B2 / M / M+inv and of horizontal FL on SWaT 2015.

Exact counts from model shapes, the epochs / rounds actually run (result files) and the window counts of
the dataset; float32 = 4 bytes, no compression, no protocol overhead. The serialized state_dict size of
each zone model is printed as a check of the parameter count.

Split-learning protocol counted for M (labels stay in the zone): per training step and zone, h_z goes up
and dL/dh_z comes down (batch x d each); the L3 prediction of zone z's last-step tags goes down and
dL/dprediction comes back up (batch x n_z each). Validation passes count the forward messages only.
In operation, per second and zone: h_z (d) and s_z, c_z, alarm bit (3) up, the prediction (n_z) down;
M+inv and B2 add the conduit signals of D4 (configs/zones_swat.yaml). Upper bound: every epoch is
counted with the training-window count (maintenance epochs run on fewer windows).

Horizontal FL: per round and zone every client downloads and uploads the shared parameters
(FedPer: personal layers stay local). Totals use the rounds actually run.

Writes results/comm_cost.{md,json}.  Usage: python scripts/19_comm_cost.py
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config  # noqa: E402

from gradrl.data import build_dataset  # noqa: E402
from gradrl.k1_detector import LSTMAutoencoder  # noqa: E402

RES = ZFL_ROOT / "results"
B = 4                      # bytes per float32
DAY = 86400


def n_params(n_tags: int, hidden: int, latent: int) -> tuple[int, int]:
    m = LSTMAutoencoder(n_tags, hidden, latent)
    buf = io.BytesIO()
    torch.save(m.state_dict(), buf)
    return int(sum(p.numel() for p in m.state_dict().values())), buf.getbuffer().nbytes


def human(b: float) -> str:
    for u in ("B", "kB", "MB", "GB", "TB"):
        if abs(b) < 1000:
            return f"{b:.1f} {u}"
        b /= 1000
    return f"{b:.1f} PB"


def main() -> None:
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    stride, bs = int(cfg["window"]["train_stride"]), int(cfg["k1"]["batch_size"])
    n_tr = len(np.flatnonzero(ds.mask("train", normal=True))[::stride])
    n_va = len(np.flatnonzero(ds.mask("val", normal=True))[::stride])
    n_raw_train = int(ds.mask("train", normal=True).sum())          # raw seconds of training normal
    conduit = len(zcfg["conduit_signals"]["invariants"]) + len(zcfg["conduit_signals"]["hazard"])
    hid, d8 = zcfg["zone_k1"]["hidden"], zcfg["zone_k1"]["latent"]

    vert = {int(f.stem.split("seed")[1]): json.loads(f.read_text()) for f in sorted(RES.glob("vertical_seed*.json"))}
    zones = next(iter(vert.values()))["zones"]
    nz = {z: len(t) for z, t in zones.items()}
    n_all = sum(nz.values())
    out = {"seeds": sorted(vert), "train_windows": n_tr, "val_windows": n_va, "batch": bs, "zones": nz,
           "conduit_floats": conduit}

    # ------------------------------------------------------------- operation, bytes per day
    op = {
        "B0": n_all * B * DAY,
        "B1": len(nz) * 2 * B * DAY,                                   # score + alarm bit per zone
        "B2": (len(nz) * 2 + conduit) * B * DAY,
    }
    for name, d in (("M", d8), ("M_d16", 16)):
        per_zone = {z: (d + 3 + n) for z, n in nz.items()}
        op[name] = sum(per_zone.values()) * B * DAY
        op[name + "+inv"] = op[name] + conduit * B * DAY
    out["operation_bytes_per_day"] = op

    # ------------------------------------------------------------- training, bytes per run
    tr = {"B0": n_raw_train * n_all * B, "B1": 0, "B2": 0}
    steps = int(np.ceil(n_tr / bs))
    for tag, d in (("", d8), ("_d16", 16)):
        files = sorted(RES.glob(f"vertical{tag}_seed*.json"))
        if not files:
            continue
        ep = [len(json.loads(f.read_text())["models"]["M"]["history"]["val"]) for f in files]
        per_epoch = sum(n_tr * (2 * d + 2 * n) + n_va * (d + n) for n in nz.values()) * B
        tr["M" + tag] = {"epochs": ep, "bytes_mean": float(np.mean(ep) * per_epoch),
                         "bytes_per_epoch": per_epoch, "steps_per_epoch": steps}
    out["training_bytes"] = tr

    # ------------------------------------------------------------- horizontal FL
    pz = {z: n_params(n, hid, d8) for z, n in nz.items()}
    out["zone_model_params"] = {z: {"params": p, "serialized_bytes": s} for z, (p, s) in pz.items()}
    fl = {}
    for f in sorted(RES.glob("horizontal*_seed*.json")):
        if "smoke" in f.stem:
            continue
        r = json.loads(f.read_text())
        for key, v in r["variants"].items():
            if key.startswith("local") or "@" in key:
                continue
            tot, rounds = 0, []
            for z, inf in v["train_info"].items():
                shared = inf.get("shared_params") or (pz[z][0] - (hid * nz[z] + nz[z])   # out = Linear(hidden, n_z)
                                                      if key.startswith("fedper") else pz[z][0])
                clients = len(inf.get("clients", ["2015", "A10", "A11"]))
                tot += inf["rounds"] * clients * 2 * shared * B
                rounds.append(inf["rounds"])
            fl.setdefault(key, []).append({"file": f.name, "bytes": tot, "rounds": rounds})
    out["horizontal"] = {k: {"bytes_mean": float(np.mean([x["bytes"] for x in v])),
                             "rounds_mean": float(np.mean([np.mean(x["rounds"]) for x in v])), "runs": len(v)}
                         for k, v in sorted(fl.items())}

    (RES / "comm_cost.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    L = ["# Communication cost (DESIGN 8.5), SWaT 2015", "",
         f"float32, no compression or protocol overhead. Train windows {n_tr} (stride {stride}), val {n_va}, "
         f"batch {bs}; zone tags {nz}; conduit signals {conduit} floats/s.", "",
         "## Operation (per day)", "", "| variant | bytes / day | floats / s |", "|---|---|---|"]
    L += [f"| {k} | {human(v)} | {v / B / DAY:.0f} |" for k, v in op.items()]
    L += ["", "## Training (per run)", "", "| variant | bytes | note |", "|---|---|---|",
          f"| B0 | {human(tr['B0'])} | raw training normal ({n_raw_train} s x {n_all} tags) sent once |",
          "| B1 / B2 | 0 | zones train locally |"]
    for k, v in tr.items():
        if isinstance(v, dict):
            L.append(f"| {k} | {human(v['bytes_mean'])} | split learning, epochs {v['epochs']}, upper bound |")
    L += ["", "## Horizontal FL (per run, all 5 zones, all clients)", "",
          "| key | bytes (mean) | rounds (mean over zones) | runs |", "|---|---|---|---|"]
    L += [f"| {k} | {human(v['bytes_mean'])} | {v['rounds_mean']:.1f} | {v['runs']} |" for k, v in out["horizontal"].items()]
    L += ["", "Zone model parameters (hidden 32, latent 8): " +
          ", ".join(f"{z} {p} ({human(s)} serialized)" for z, (p, s) in pz.items())]
    (RES / "comm_cost.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L).encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
