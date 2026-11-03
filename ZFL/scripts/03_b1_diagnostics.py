"""Where do the B1 false alarms come from? (diagnostic for gate G2, nothing is tuned here)

For each zone detector of B1 (maintained models of one seed): share of windows above threshold and
persistent false alarms per hour on validation normal and on attack-period normal, per test day.

Usage:  python scripts/03_b1_diagnostics.py --seed 42
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config  # noqa: E402

from gradrl.data import build_dataset  # noqa: E402
from gradrl.k1_detector import K1Detector, persistent_alarms  # noqa: E402

from zfl.baselines import _onsets, zone_ratios  # noqa: E402


def main(seed: int) -> None:
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    pers = cfg["k1"]["persistence"]
    art = ZFL_ROOT / "artifacts"
    dets = [("B0", K1Detector.load(art / "B0" / f"seed{seed}" / "central"))]
    dets += [(z, K1Detector.load(art / "B1" / f"seed{seed}" / z)) for z in zcfg["zones"]]
    R, _ = zone_ratios(ds, dets)
    ts = pd.DatetimeIndex(ds.frame["_t"].to_numpy()[ds.end]) if "_t" in ds.frame else None
    rows = []
    for name, mask in (("val", ds.mask("val", normal=True)), ("test", ds.mask("test", normal=True))):
        hours = mask.sum() / 3600
        for j, (z, _) in enumerate(dets):
            ka = persistent_alarms(R[:, j] > 1.0, ds.episode, pers["k"], pers["n"])
            rows.append({"set": name, "detector": z, "exceed": float((R[mask, j] > 1).mean()),
                         "median_ratio": float(np.median(R[mask, j])), "fa_per_hour": _onsets(ka[mask]) / hours})
    out = {"seed": seed, "overall": rows}
    if ts is not None:
        nt = ds.mask("test", normal=True)
        day = ts.normalize()
        out["test_exceed_by_day"] = {
            str(d.date()): {z: float((R[nt & (day == d), j] > 1).mean()) for j, (z, _) in enumerate(dets)}
            for d in sorted(set(day[nt]))}
    p = ZFL_ROOT / "results" / f"b1_diagnostics_seed{seed}.json"
    p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(pd.DataFrame(rows).to_string(index=False))
    if ts is not None:
        print(pd.DataFrame(out["test_exceed_by_day"]).T.round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    main(ap.parse_args().seed)
