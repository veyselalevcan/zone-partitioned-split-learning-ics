"""Robustness of the attack-level statistics (DESIGN.md 16.B), stored JSONs only.

For Split-Fusion − Zone-Local (M − B1) and Split-Fusion+Inv − Central (M+inv − B0) at 1 FA/h, under the
primary rule (P0, stored at_1.0) and, when results/calib_seed*.json exist, leave-one-day-out (P4):
  1 seed stability, 2 cluster bootstrap (attack day, target stage), 3 two-level bootstrap (attacks, seeds),
  4 leave-one-day-out of attacks, 5 minimum detectable effect of the sign-flip test, 6 attack-type breakdown.
No reading rule; these qualify the DESIGN 11 results.

Usage:  python scripts/35_stat_robustness.py   -> results/stat_robustness.{md,json}
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402

SEEDS = (42, 43, 44, 45, 46)
RES = ZFL_ROOT / "results"
B = 10000
COMPS = (("M", "B1", "Split-Fusion − Zone-Local"), ("M+inv", "B0", "Split-Fusion+Inv − Central"))


def attack_table() -> dict:
    y = yaml.safe_load((ZFL_ROOT.parent / "GRAD-RL" / "knowledge" / "swat" / "attacks.yaml").read_text(encoding="utf-8"))
    out = {}
    for a in y["attacks"]:
        st = list(a.get("stages") or [])
        n_pts = len(a.get("points") or [])
        typ = "multi-stage" if len(set(st)) > 1 else ("single-stage single-point" if n_pts <= 1
                                                       else "single-stage multi-point")
        out[int(a["id"])] = {"day": str(a["start"])[:10], "stage": f"P{st[0]}" if st else "?", "type": typ}
    return out


def load(protocol: str) -> tuple[dict, list[int]] | None:
    """variant -> seed -> set(detected ids) at 1 FA/h; scored attack ids."""
    det = {}
    if protocol == "P0":
        for s in SEEDS:
            v = {**json.loads((RES / f"baselines_seed{s}.json").read_text(encoding="utf-8"))["variants"],
                 **json.loads((RES / f"vertical_seed{s}.json").read_text(encoding="utf-8"))["variants"]}
            for name in ("M", "B1", "M+inv", "B0"):
                det.setdefault(name, {})[s] = set(v[name]["at_1.0"]["detected_ids"])
            scored = sorted(p["attack"] for p in v["B0"]["per_attack"])
    else:
        if not all((RES / f"calib_seed{s}.json").exists() for s in SEEDS):
            return None
        for s in SEEDS:
            v = json.loads((RES / f"calib_seed{s}.json").read_text(encoding="utf-8"))["variants"]
            for name in ("M", "B1", "M+inv", "B0"):
                det.setdefault(name, {})[s] = set(v[name]["1.0"][protocol]["detected_ids"])
        scored = sorted(p["attack"] for p in json.loads((RES / f"baselines_seed{SEEDS[0]}.json")
                                                        .read_text(encoding="utf-8"))["variants"]["B0"]["per_attack"])
    return det, scored


def signflip_p(d: np.ndarray) -> float:
    nz = np.abs(d[d != 0])
    if len(nz) == 0:
        return 1.0
    obs = abs(d.sum())
    if len(nz) <= 20:
        tot = np.array(list(itertools.product((1, -1), repeat=len(nz)))) @ nz
        return float((np.abs(tot) >= obs - 1e-9).mean())
    s = np.random.default_rng(0).choice((1, -1), (100000, len(nz)))
    return float((np.abs(s @ nz) >= obs - 1e-9).mean())


def ci(x: np.ndarray) -> list[float]:
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


def analyse(det: dict, scored: list[int], new: str, ref: str, tab: dict) -> dict:
    A = np.array(scored)
    # per seed x attack difference in detection (0/1)
    D = np.array([[int(a in det[new][s]) - int(a in det[ref][s]) for a in A] for s in SEEDS], float)
    d = D.mean(0)                                           # seed-mean per attack
    rng = np.random.default_rng(16)
    out = {"diff": float(d.sum()), "p": signflip_p(d), "nonzero": int((d != 0).sum())}
    # 1 seed stability
    per_seed = D.sum(1)
    out["per_seed"] = {str(s): float(x) for s, x in zip(SEEDS, per_seed)}
    out["seeds_positive"] = int((per_seed > 0).sum())
    # 2 cluster bootstrap
    for key in ("day", "stage"):
        lab = np.array([tab[a][key] for a in A])
        groups = sorted(set(lab))
        sums = np.array([d[lab == g].sum() for g in groups])
        bs = sums[rng.integers(0, len(groups), (B, len(groups)))].sum(1)
        out[f"cluster_{key}"] = {"groups": {g: float(x) for g, x in zip(groups, sums)},
                                 "n_attacks": {g: int((lab == g).sum()) for g in groups}, "ci": ci(bs)}
    # 3 two-level bootstrap
    ia = rng.integers(0, len(A), (B, len(A)))
    is_ = rng.integers(0, len(SEEDS), (B, len(SEEDS)))
    bs = np.array([D[is_[b]][:, ia[b]].mean(0).sum() for b in range(B)])
    out["two_level_ci"] = ci(bs)
    out["attack_only_ci"] = ci(d[rng.integers(0, len(A), (B, len(A)))].sum(1))
    # 4 leave one day out
    days = np.array([tab[a]["day"] for a in A])
    out["drop_day"] = {g: {"diff": float(d[days != g].sum()), "p": signflip_p(d[days != g]),
                           "n_attacks": int((days != g).sum())} for g in sorted(set(days))}
    # 5 minimum detectable effect: shift the observed |d| magnitudes, draw signs with P(+) = q,
    # find the smallest expected sum at which the two-sided sign-flip test rejects in >= 80 % of draws
    mag = np.abs(d[d != 0])
    mde = None
    if len(mag):
        for q in np.arange(0.5, 1.0001, 0.025):
            sims = rng.random((2000, len(mag))) < q
            dd = np.where(sims, mag, -mag)
            power = np.mean([signflip_p(x) < 0.05 for x in dd])
            if power >= 0.8:
                mde = {"share_positive": float(q), "expected_diff": float((2 * q - 1) * mag.sum()), "power": float(power)}
                break
    out["mde_80"] = mde
    # 6 attack type
    typ = np.array([tab[a]["type"] for a in A])
    out["by_type"] = {t: {"n_attacks": int((typ == t).sum()), "diff": float(d[typ == t].sum()),
                          "p": signflip_p(d[typ == t])} for t in sorted(set(typ))}
    return out


def main() -> None:
    tab = attack_table()
    res = {"design": "16.B", "seeds": list(SEEDS)}
    L = ["# Robustness of the attack-level statistics (DESIGN 16.B; qualifies DESIGN 11, no reading rule)", ""]
    for prot in ("P0", "P4"):
        got = load(prot)
        if got is None:
            L += [f"{prot}: calibration results not available yet.", ""]
            continue
        det, scored = got
        L += [f"## {prot} ({'test-period normal, primary rule' if prot == 'P0' else 'leave-one-day-out calibration'}), "
              f"1 FA/h, {len(scored)} attacks", ""]
        for new, ref, title in COMPS:
            r = analyse(det, scored, new, ref, tab)
            res.setdefault(prot, {})[f"{new} vs {ref}"] = r
            L += [f"### {title}", "",
                  f"- Sum of seed-mean differences {r['diff']:+.1f}, sign-flip p = {r['p']:.4f} "
                  f"({r['nonzero']} attacks with d != 0); attack bootstrap CI [{r['attack_only_ci'][0]:+.1f}, "
                  f"{r['attack_only_ci'][1]:+.1f}].",
                  "- Per seed: " + ", ".join(f"{s}: {x:+.0f}" for s, x in r["per_seed"].items())
                  + f" ({r['seeds_positive']} of {len(SEEDS)} positive).",
                  f"- Cluster bootstrap by attack day: CI [{r['cluster_day']['ci'][0]:+.1f}, {r['cluster_day']['ci'][1]:+.1f}] "
                  "(per day " + ", ".join(f"{g}: {x:+.1f} of {r['cluster_day']['n_attacks'][g]}"
                                          for g, x in r["cluster_day"]["groups"].items()) + ").",
                  f"- Cluster bootstrap by target stage: CI [{r['cluster_stage']['ci'][0]:+.1f}, "
                  f"{r['cluster_stage']['ci'][1]:+.1f}] (per stage " + ", ".join(
                      f"{g}: {x:+.1f} of {r['cluster_stage']['n_attacks'][g]}" for g, x in r["cluster_stage"]["groups"].items()) + ").",
                  f"- Two-level bootstrap (attacks, then seeds): CI [{r['two_level_ci'][0]:+.1f}, {r['two_level_ci'][1]:+.1f}].",
                  "- Attack day removed: " + "; ".join(f"without {g}: {x['diff']:+.1f}, p = {x['p']:.3f} (n = {x['n_attacks']})"
                                                       for g, x in r["drop_day"].items()) + ".",
                  "- Minimum detectable effect (80 % power, alpha 0.05, observed magnitudes): "
                  + ("none within the grid" if r["mde_80"] is None else
                     f"expected sum {r['mde_80']['expected_diff']:+.1f} (share positive {r['mde_80']['share_positive']:.3f})") + ".",
                  "- By attack type: " + "; ".join(f"{t}: {x['diff']:+.1f} of {x['n_attacks']} (p = {x['p']:.3f})"
                                                   for t, x in r["by_type"].items()) + ".", ""]
    (RES / "stat_robustness.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (RES / "stat_robustness.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
