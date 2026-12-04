"""Attack windows and "visible" flags for SWaT A12 (Mar 2026) and CISS 2019 (DESIGN.md section 6, Phase 6b).

Uses only the attack lists and the process data; no detector output is read.

  A12   windows from A12_list_of_attacks.csv (local time = t_stamp time, inventory E2)
  CISS  windows from the AL/AR entries of CISS2019_list_of_attacks.csv: successful launches (AL,
        Success = 1) that name a process tag (P/MV/UV/LIT/FIT/AIT/PIT/DPIT + 3 digits, or "pump 1xx");
        end = the matching AR entry (same id and description) if any, else launch + 5 min (A12 attacks
        last 2-5 min); overlapping windows of the same day merged. IT-only entries are left out.
  normal (both): rows >= 30 min away from every listed entry or window of the day (CISS: all AL/AR
        entries incl. failed and engineer actions), after the start-up hour of the day.
  visible: the measured-impact rule of 5.2 (ranges q0.1/q99.9 of the campaign's own normal rows;
        actuators: state never seen in those rows; >= 30 s during the window or 300 s after;
        tags already outside in the 300 s before ignored; AIT* and AIT201/P201 excluded).

Output: ../labels/extra_attacks.csv (campaign, id, start, end, targets, target_zones, visible,
impact_zones, description) and ../labels/extra_normal_<campaign>.npy is not written (the normal rule is
recomputed by zfl.extra).

Usage:  python scripts/13_extra_labels.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.extra import load_campaign, ciss_entries, normal_mask  # noqa: E402
from zfl.zones import ZFL_ROOT, is_actuator, load_zone_config, zone_of  # noqa: E402

from zfl.sites import ITRUST  # noqa: E402

TAGS = pd.read_csv(ITRUST / "swat_tag_map_2015_2019plus.csv")["tag2015"].tolist()


def runs_at_least(mask: np.ndarray, n: int) -> bool:
    c = np.convolve(mask.astype(np.int32), np.ones(n, dtype=np.int32), mode="valid")
    return bool((c >= n).any())


def main() -> None:
    zcfg = load_zone_config("swat")
    imp = zcfg["impact"]
    feats = [f for f in TAGS if f not in imp["exclude"] and not any(f.startswith(p) for p in imp["exclude_prefix"])]
    rows = []
    for camp in ("A12", "CISS"):
        c = load_campaign(camp, TAGS)
        X, t = c.X[:, [TAGS.index(f) for f in feats]], c.t
        nm = normal_mask(c)
        ref = X[nm]
        act = np.array([is_actuator(f) for f in feats])
        lo, hi = np.percentile(ref, imp["quantiles"][0], 0), np.percentile(ref, imp["quantiles"][1], 0)
        seen = [set(np.unique(ref[:, j])) if act[j] else None for j in range(len(feats))]

        def outside(sel):
            x = X[sel]
            o = np.zeros(x.shape, bool)
            o[:, ~act] = (x[:, ~act] < lo[~act]) | (x[:, ~act] > hi[~act])
            for j in np.flatnonzero(act):
                o[:, j] = ~np.isin(x[:, j], list(seen[j]))
            return o

        for a in c.attacks:
            s, e = np.datetime64(a["start"]), np.datetime64(a["end"])
            during = np.flatnonzero((t >= s) & (t <= e + np.timedelta64(imp["after_s"], "s")))
            before = np.flatnonzero((t >= s - np.timedelta64(imp["pre_s"], "s")) & (t < s))
            if not len(during):
                continue
            o, pre = outside(during), outside(before).any(0) if len(before) else np.zeros(len(feats), bool)
            hit = [f for j, f in enumerate(feats) if not pre[j] and runs_at_least(o[:, j], imp["min_out_s"])]
            zones = sorted({zone_of(f, zcfg) for f in hit})
            rows.append({"campaign": camp, "id": a["id"], "start": str(a["start"]), "end": str(a["end"]),
                         "targets": ";".join(a["targets"]),
                         "target_zones": ";".join(sorted({zone_of(f, zcfg) for f in a["targets"] if f in TAGS})),
                         "visible": bool(hit), "impact_zones": ";".join(zones), "impact_tags": ";".join(hit),
                         "description": a["description"]})
        print(f"{camp}: {len(c.attacks)} windows, {sum(r['visible'] for r in rows if r['campaign'] == camp)} visible, "
              f"normal rows {int(nm.sum())} ({nm.sum() / 3600:.1f} h)")
    out = ZFL_ROOT.parent / "labels" / "extra_attacks.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(pd.DataFrame(rows)[["campaign", "id", "start", "targets", "visible", "impact_zones"]].to_string())


if __name__ == "__main__":
    main()
