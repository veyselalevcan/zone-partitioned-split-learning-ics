"""Cross-stage / cross-zone labels for the 41 SWaT 2015 attacks (DESIGN.md 5.2).

Run once, before any ZFL detector exists. Uses only the official attack list and the process data
(train-normal ranges); no detector output is read.

  documented  targets in more than one stage, or the stated intent names an asset of another stage
  measured    cross-zone if impact is seen outside the target zones or in >= 2 zones; a zone has impact
              if at least one tag outside its train-normal [q0.1, q99.9] range (continuous tags)
              or in a state never seen in train normal (actuators) for >= 30 s during the attack or the
              300 s after it; tags already outside the range in the 300 s before the attack are ignored

Output: ../labels/cross_stage_2015.csv and .json (summary).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, is_actuator, load_zone_config, stage_of, zone_of  # noqa: E402

from gradrl.data import NORMAL, load_frame, load_swat_attacks  # noqa: E402
from gradrl.config import load_yaml  # noqa: E402


def runs_at_least(mask: np.ndarray, n: int) -> bool:
    """True if `mask` has a run of at least n consecutive True values."""
    if n <= 1:
        return bool(mask.any())
    c = np.convolve(mask.astype(np.int32), np.ones(n, dtype=np.int32), mode="valid")
    return bool((c >= n).any())


def intent_stages(text: str) -> set[int]:
    """Stages of assets named in the intent text: tags (P-501, T401) and 'Tank 301'."""
    return {int(m) for m in re.findall(r"(?:\b[A-Z]{1,4}-?\s?|\bTank\s)(\d)\d\d\b", text or "", flags=re.I)}


def main() -> None:
    zcfg = load_zone_config("swat")
    imp = zcfg["impact"]
    cfg = grad_rl_config(zcfg)
    df, feats = load_frame(cfg)
    feats = [f for f in feats if f not in imp["exclude"]
             and not any(f.startswith(p) for p in imp.get("exclude_prefix", []))]
    t = df["_t"].to_numpy()
    split = df["_split"].to_numpy()
    normal_train = (df["_cls"].to_numpy() == NORMAL) & (split == "train")

    X = df[feats].to_numpy(dtype=np.float64)
    Xn = X[normal_train]
    act = np.array([is_actuator(f) for f in feats])
    lo = np.percentile(Xn, imp["quantiles"][0], axis=0)
    hi = np.percentile(Xn, imp["quantiles"][1], axis=0)
    seen_states = [set(np.unique(Xn[:, j])) if act[j] else None for j in range(len(feats))]

    def outside(rows: np.ndarray) -> np.ndarray:
        """rows x features boolean: tag outside its normal behaviour."""
        x = X[rows]
        out = (x < lo) | (x > hi)
        for j in np.flatnonzero(act):
            out[:, j] = ~np.isin(x[:, j], list(seen_states[j]))
        return out

    raw = load_yaml(cfg.resolve(cfg["dataset"]["attacks"]))["attacks"]   # all 41, incl. no technique
    used = {a["id"] for a in load_swat_attacks(cfg)}
    aid = df["_attack"].to_numpy()
    sec = np.timedelta64(1, "s")
    rows_out = []
    for a in raw:
        st, en = np.datetime64(a["start"]), np.datetime64(a["end"])
        tgt_st = sorted({stage_of(p) for p in a["points"]})
        tgt_z = sorted({zone_of(p, zcfg) for p in a["points"]})
        int_st = sorted(intent_stages(str(a.get("intent", ""))) - set(tgt_st))
        int_z = sorted({zone_of(f"X{s}01", zcfg) for s in int_st} - set(tgt_z))
        doc_stage = len(tgt_st) > 1 or bool(int_st)
        doc_zone = len(tgt_z) > 1 or bool(int_z)

        win = np.flatnonzero((df["_file"].to_numpy() == "attack") & (t >= st) & (t <= en + imp["after_s"] * sec))
        pre = np.flatnonzero((df["_file"].to_numpy() == "attack") & (t >= st - imp["pre_s"] * sec) & (t < st))
        affected: list[str] = []
        if len(win):
            o = outside(win)
            pre_out = outside(pre).any(axis=0) if len(pre) else np.zeros(len(feats), bool)
            for j, f in enumerate(feats):
                if not pre_out[j] and runs_at_least(o[:, j], int(imp["min_out_s"])):
                    affected.append(f)
        mz = sorted({zone_of(f, zcfg) for f in affected})
        sp = pd.Series(split[aid == a["id"]]).mode()
        rows_out.append({
            "id": a["id"],
            "split": sp.iloc[0] if len(sp) else ("not_in_data" if a["id"] in used else "no_technique"),
            "physical_impact": bool(a.get("physical_impact", False)),
            "technique": a.get("technique") or "",
            "targets": ";".join(a["points"]),
            "target_stages": ";".join(map(str, tgt_st)),
            "target_zones": ";".join(tgt_z),
            "intent": str(a.get("intent", "")),
            "intent_other_stages": ";".join(map(str, int_st)),
            "doc_cross_stage": doc_stage,
            "doc_cross_zone": doc_zone,
            "measured_zones": ";".join(mz),
            # PLAN 5: "impact on other stages" -> impact outside the target zones, or in >= 2 zones
            "measured_cross_zone": len(mz) >= 2 or bool(set(mz) - set(tgt_z)),
            "measured_beyond_targets": bool(set(mz) - set(tgt_z)),
            "affected_tags": ";".join(affected),
        })

    out = pd.DataFrame(rows_out)
    lab = ZFL_ROOT.parent / "labels"
    lab.mkdir(exist_ok=True)
    out.to_csv(lab / "cross_stage_2015.csv", index=False)

    scored = out[out["split"].isin(["train", "val", "test"])]
    summary = {
        "n_attacks_list": len(out),
        "n_scored_attacks": len(scored),
        "split_counts": scored["split"].value_counts().to_dict(),
        "doc_cross_stage": out.loc[out.doc_cross_stage, "id"].tolist(),
        "doc_cross_zone": out.loc[out.doc_cross_zone, "id"].tolist(),
        "doc_cross_zone_scored": scored.loc[scored.doc_cross_zone, "id"].tolist(),
        "measured_cross_zone": out.loc[out.measured_cross_zone, "id"].tolist(),
        "measured_cross_zone_scored": scored.loc[scored.measured_cross_zone, "id"].tolist(),
        "either_cross_zone_scored": scored.loc[scored.doc_cross_zone | scored.measured_cross_zone, "id"].tolist(),
        "agreement_doc_vs_measured_scored": float((scored.doc_cross_zone == scored.measured_cross_zone).mean()),
        "settings": imp,
    }
    with open(lab / "cross_stage_2015.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
