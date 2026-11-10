"""RQ7 5-seed table: GRAD-RL chain on M+inv at the matched operating point m* vs B0 (v2.1).

Reads only the live_analysis JSON files (one at a time); trains and runs nothing.
Writes results/rq7_5seed_table.md and .json.

Usage:  python scripts/24_rq7_table.py
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

RES = ZFL_ROOT / "results"
# B0 reference (GRAD-RL v2.1), read-only. Sibling checkout; identical copy sits in ZFL_ROOT.parent / GRAD-RL.
B0_FILE = ZFL_ROOT.parent.parent / "FL-WGAN-GP-GRAD-RL" / "GRAD-RL" / "results" / "swat" / "live_analysis_v2.1.json"
SEEDS = {42: "live_analysis_M_seed42_m1.7.json", 43: "live_analysis_M_seed43_m2.45.json",
         44: "live_analysis_M_seed44_m1.75.json", 45: "live_analysis_M_seed45_m2.25.json",
         46: "live_analysis_M_seed46_m2.25.json"}
MSTAR = {42: 1.7, 43: 2.45, 44: 1.75, 45: 2.25, 46: 2.25}

# (label, block, key, is_rate_dict)
METRICS = [
    ("detection, all 36", "all", "detection_rate", True),
    ("detection, unseen test 6", "unseen_test", "detection_rate", True),
    ("median detection delay (s)", "all", "detection_delay_s_median", False),
    ("technique accuracy", "all", "technique_accuracy", True),
    ("location accuracy", "all", "location_accuracy", True),
    ("appropriate response (incident-based)", "all", "appropriate_response_rate", True),
    ("appropriate response, strict", "all", "appropriate_response_rate_strict", True),
    ("median response delay (s)", "all", "response_delay_s_median", False),
    ("incidents with a human request", "all", "share_with_human_request", True),
    ("false incidents / day", "normal_operation", "false_incidents_per_day", False),
    ("disruptive actions / day", "normal_operation", "disruptive_actions_per_day", False),
    ("human requests / day", "normal_operation", "human_requests_per_day", False),
    ("alarm time share on normal", "normal_operation", "alarm_time_share", False),
]


def jload(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def summary(a: dict) -> dict:
    out = {}
    for label, blk, key, rate in METRICS:
        v = a[blk][key]
        out[label] = float(v["value"] if rate else v)
    out["_detected_count_all"] = int(sum(bool(x["detected"]) for x in a["per_attack"]))
    return out


def flags(a: dict, key: str) -> dict[int, bool]:
    return {int(p["attack"]): bool(p.get(key) or False) for p in a["per_attack"]}


def mcnemar(ref, new) -> dict:
    ref, new = np.asarray(ref, bool), np.asarray(new, bool)
    ro, no = int((ref & ~new).sum()), int((~ref & new).sum())
    return {"b0_only": ro, "m_only": no, "p": float(binomtest(ro, ro + no).pvalue) if ro + no else 1.0}


def signflip_p(d: np.ndarray) -> tuple[float, str]:
    nz = d[np.abs(d) > 1e-12]
    if len(nz) == 0:
        return 1.0, "exact"
    assert len(nz) <= 24, "too many nonzero attacks for exact enumeration"
    obs = abs(nz.sum())
    signs = np.array(list(itertools.product((-1.0, 1.0), repeat=len(nz))))
    return float((np.abs(signs @ nz) >= obs - 1e-12).mean()), "exact"


def fmt(x: float, label: str) -> str:
    if "(s)" in label:
        return f"{x:.1f}"
    if "/ day" in label:
        return f"{x:.1f}"
    return f"{x:.3f}" if "share on normal" in label else f"{x:.2f}"


def main() -> None:
    b0 = jload(B0_FILE)
    sb0 = summary(b0)
    ids = sorted(int(p["attack"]) for p in b0["per_attack"])
    flag_b0 = {k: flags(b0, k) for k in ("detected", "appropriate_response")}
    summ, flag_m = {}, {}
    for s, fn in SEEDS.items():
        a = jload(RES / fn)
        assert sorted(int(p["attack"]) for p in a["per_attack"]) == ids
        summ[s] = summary(a)
        flag_m[s] = {k: flags(a, k) for k in ("detected", "appropriate_response")}
        del a

    agg = {}
    for label, *_ in METRICS:
        v = np.array([summ[s][label] for s in SEEDS])
        agg[label] = {"mean": float(v.mean()), "min": float(v.min()), "max": float(v.max())}

    paired = {}
    for k in ("detected", "appropriate_response"):
        rb = np.array([flag_b0[k][i] for i in ids])
        per_seed, pool_ref, pool_new, M = {}, [], [], []
        for s in SEEDS:
            m = np.array([flag_m[s][k][i] for i in ids])
            r = mcnemar(rb, m)
            r["b0_only_ids"] = [i for i, x, y in zip(ids, rb, m) if x and not y]
            r["m_only_ids"] = [i for i, x, y in zip(ids, rb, m) if not x and y]
            per_seed[s] = r
            pool_ref.append(rb); pool_new.append(m); M.append(m)
        pooled = mcnemar(np.concatenate(pool_ref), np.concatenate(pool_new))
        d = np.array(M).mean(0) - rb.astype(float)
        p_perm, kind = signflip_p(d)
        paired[k] = {"per_seed": per_seed, "pooled_5x36": pooled,
                     "attack_level": {"diff_sum": float(d.sum()), "n_nonzero": int((np.abs(d) > 1e-12).sum()),
                                      "perm_p": p_perm, "perm_kind": kind,
                                      "per_attack_diff_nonzero": {str(i): round(float(x), 3) for i, x in zip(ids, d) if abs(x) > 1e-12}}}

    ppo = sorted(p.name for p in RES.glob("live_analysis_M_seed*_ppo*.json"))
    result = {"b0_file": str(B0_FILE), "seed_files": SEEDS, "m_star": MSTAR, "B0": sb0, "seeds": {str(s): v for s, v in summ.items()},
              "aggregate": agg, "paired_vs_b0": paired, "ppo_retrained_runs_not_used": ppo}
    (RES / "rq7_5seed_table.json").write_text(json.dumps(result, indent=1), encoding="utf-8")

    L = ["# RQ7: GRAD-RL chain on M+inv at matched m* vs B0 (v2.1), 5 seeds", "",
         "Generated by `scripts/24_rq7_table.py` from the live_analysis JSON files only. "
         "v2.1 PPO policy in all runs; m* per seed matches raw K1 exceedance onsets on attack-period normal to B0.", "",
         "## Table", "",
         "| metric | B0 | " + " | ".join(f"s{s} (m*={MSTAR[s]})" for s in SEEDS) + " | mean | min-max |",
         "|---|---|" + "---|" * (len(SEEDS) + 2)]
    for label, *_ in METRICS:
        L.append(f"| {label} | {fmt(sb0[label], label)} | " + " | ".join(fmt(summ[s][label], label) for s in SEEDS)
                 + f" | {fmt(agg[label]['mean'], label)} | {fmt(agg[label]['min'], label)} to {fmt(agg[label]['max'], label)} |")
    L += ["", "Detected attacks of 36: B0 " + str(sb0["_detected_count_all"]) + "; M+inv "
          + ", ".join(f"s{s} {summ[s]['_detected_count_all']}" for s in SEEDS) + ".", "",
          "## Per-attack paired comparison vs B0", "",
          "Per seed: B0-only / M-only attack ids, exact McNemar p. Pooled: 5 x 36 pairs. "
          "Attack level: per-attack mean over the 5 seeds minus B0, sign-flip permutation test with exact enumeration "
          "(attack is the unit).", ""]
    for k, title in (("detected", "Detection"), ("appropriate_response", "Appropriate response (incident-based)")):
        P = paired[k]
        L += [f"### {title}", "", "| seed | B0-only ids | M-only ids | B0-only / M-only | p |", "|---|---|---|---|---|"]
        for s in SEEDS:
            r = P["per_seed"][s]
            L.append(f"| {s} | {', '.join('#%d' % i for i in r['b0_only_ids']) or '-'} | "
                     f"{', '.join('#%d' % i for i in r['m_only_ids']) or '-'} | {r['b0_only']}/{r['m_only']} | {r['p']:.3g} |")
        q, al = P["pooled_5x36"], P["attack_level"]
        L += [f"| pooled 5 seeds | | | {q['b0_only']}/{q['m_only']} | {q['p']:.3g} |", "",
              f"Attack level: sum of per-attack differences (M mean - B0) {al['diff_sum']:+.2f} over 36 attacks, "
              f"{al['n_nonzero']} attacks differ, sign-flip p = {al['perm_p']:.3g} ({al['perm_kind']}). "
              f"Nonzero differences: {al['per_attack_diff_nonzero']}", ""]
    L += ["## PPO-retrained runs (not used in the table)", ""] + [f"- `{n}`" for n in ppo] + [""]
    (RES / "rq7_5seed_table.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
