"""Phase 8.3: compact copy of the FL ablation results, so they can leave Colab/Drive as one small file.

Reads results/horizontal_p8*_seed*.json and keeps, per file tag, seed and variant key: the detected
attack ids at every operating point, the operating statistics and the per-round FL history
(2015-site validation loss and federated validation loss, mean over zones).
Output: results/phase8_fl_compact.json (input to 21_fl_ablation_stats.py)

Usage:  python scripts/20_fl_compact.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

RES = Path(__file__).resolve().parent.parent / "results"
POINTS = ["default", "at_0.5", "at_1.0", "at_2.0"]
SCALARS = ["fa_per_hour", "window_fpr", "zone_accuracy", "median_mttd_s"]


def detected(r: dict, point: str) -> list[int]:
    if point == "default":
        return sorted(p["attack"] for p in r["per_attack"] if p["detected"])
    return sorted(r[point]["detected_ids"])


def history(info: dict) -> dict:
    """Mean over zones per round; zones that stopped early keep their last value."""
    hs = [i["history"] for i in info.values() if i.get("history")]
    if not hs:
        return {}
    n = max(len(h) for h in hs)
    pad = lambda h, k: [x[k] if k != "site_val" else x[k]["2015"] for x in h] + \
        [h[-1][k] if k != "site_val" else h[-1][k]["2015"]] * (n - len(h))
    return {"fed_val": np.mean([pad(h, "fed_val") for h in hs], 0).tolist(),
            "site_val_2015": np.mean([pad(h, "site_val") for h in hs], 0).tolist()}


def main() -> None:
    out = {}
    for f in sorted(RES.glob("horizontal_p8*_seed*.json")):
        tag, seed = f.stem[len("horizontal_p8"):].split("_seed")
        for key, r in json.loads(f.read_text())["variants"].items():
            info = r.get("train_info") or {}
            rec = {"attacks": sorted(p["attack"] for p in r["per_attack"]),
                   "ids": {p: detected(r, p) for p in POINTS},
                   **{k: r.get(k) for k in SCALARS},
                   "rounds": float(np.mean([i["rounds"] for i in info.values()])) if info and
                   all("rounds" in i for i in info.values()) else None,
                   "history": history(info),
                   # selection criterion of run_phase8_fl.py: 2015-site loss at each zone's best fed_val round
                   "sel_site_val": float(np.mean([min(i["history"], key=lambda x: x["fed_val"])["site_val"]["2015"]
                                                  for i in info.values()]))
                   if info and all(i.get("history") for i in info.values()) else None}
            rec["on_share_1.0"] = r["at_1.0"].get("on_share")
            for t in ("0.5", "1.0", "2.0"):
                if f"mono_{t}" in r:
                    rec["ids"][f"mono_{t}"] = sorted(r[f"mono_{t}"]["detected_ids"])
            out.setdefault(tag, {}).setdefault(seed, {})[key] = rec
    (RES / "phase8_fl_compact.json").write_text(json.dumps(out), encoding="utf-8")
    print({t: {s: sorted(v) for s, v in d.items()} for t, d in out.items()})


if __name__ == "__main__":
    main()
