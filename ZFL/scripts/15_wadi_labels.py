"""Measured-impact zones of the 14 WADI attacks (DESIGN.md D11, WADI case study protocol; rule of 5.2).

Run before any WADI detector exists; reads only the process data and the per-row labels.
  impact tag  continuous tag outside its train-normal [q0.1, q99.9] range, or actuator in a state never
              seen in train normal, for >= 30 s during the attack or the 300 s after it; tags already
              outside in the 300 s before the attack are ignored; AIT* excluded (SWaT rule revision 1)
  cross-zone  impact in >= 2 of the zones W1 / W2 / W3

Output: ../labels/wadi_attacks.csv

Usage:  python scripts/15_wadi_labels.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, load_zone_config  # noqa: E402
from zfl import wadi  # noqa: E402


def runs_at_least(mask: np.ndarray, n: int) -> bool:
    return bool((np.convolve(mask.astype(np.int32), np.ones(n, dtype=np.int32), mode="valid") >= n).any())


def main() -> None:
    imp = load_zone_config("swat")["impact"]
    df, feats = wadi.load_frame()
    feats = [f for f in feats if "_AIT_" not in f]
    X, t = df[feats].to_numpy(np.float32), df["_t"].to_numpy()
    ref = X[(df["_split"] == "train").to_numpy()]
    act = np.array([wadi.is_actuator(f) for f in feats])
    lo, hi = np.percentile(ref, imp["quantiles"][0], 0), np.percentile(ref, imp["quantiles"][1], 0)
    seen = [np.unique(ref[:, j]) if act[j] else None for j in range(len(feats))]

    def outside(sel):
        x = X[sel]
        o = np.zeros(x.shape, bool)
        o[:, ~act] = (x[:, ~act] < lo[~act]) | (x[:, ~act] > hi[~act])
        for j in np.flatnonzero(act):
            o[:, j] = ~np.isin(x[:, j], seen[j])
        return o

    rows = []
    for a in wadi.attacks_of(df):
        s, e = np.datetime64(a["start"]), np.datetime64(a["end"])
        during = np.flatnonzero((t >= s) & (t <= e + np.timedelta64(imp["after_s"], "s")))
        before = np.flatnonzero((t >= s - np.timedelta64(imp["pre_s"], "s")) & (t < s))
        o = outside(during)
        pre = outside(before).any(0) if len(before) else np.zeros(len(feats), bool)
        hit = [f for j, f in enumerate(feats) if not pre[j] and runs_at_least(o[:, j], imp["min_out_s"])]
        zones = sorted({wadi.zone_of(f) for f in hit})
        rows.append({"id": a["id"], "start": str(a["start"]), "end": str(a["end"]),
                     "minutes": round((a["end"] - a["start"]).total_seconds() / 60, 1),
                     "visible": bool(hit), "impact_zones": ";".join(zones), "cross_zone": len(zones) >= 2,
                     "impact_tags": ";".join(hit)})
    out = pd.DataFrame(rows)
    out.to_csv(ZFL_ROOT.parent / "labels" / "wadi_attacks.csv", index=False)
    print(out.drop(columns="impact_tags").to_string())
    print(f"visible {int(out.visible.sum())}/14, cross-zone {int(out.cross_zone.sum())}")


if __name__ == "__main__":
    main()
