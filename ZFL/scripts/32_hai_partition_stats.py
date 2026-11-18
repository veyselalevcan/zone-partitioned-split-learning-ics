"""Statistics for DESIGN.md 15 (HAI second plant, SWaT partition ablation). Post-hoc, secondary. Trains nothing.

15.A  reads results/hai_seed<s>.json (script 30): detection at 0.5 / 1 / 2 FA/h with on_share, attack-level
      tests H-M vs H-B1 / H-B0 / H-Mfrozen (DESIGN 11 tests), reading rules of 15.A7, localisation against the
      target processes (default threshold) with a bootstrap CI over attacks, detection of multi-process attacks.
15.B  reads results/partition_<stage|R1..R5>_seed<s>.json (script 31): per-partition fusion gain g_r, the
      partition contrast Delta = (M - B1)_stage - mean_r (M-R<r> - B1-R<r>) per attack (bootstrap CI,
      sign-flip permutation), B1-R vs B1, reading rule of 15.B3.

Usage:  python scripts/32_hai_partition_stats.py   -> results/hai_summary.{md,json}, results/partition_summary.{md,json}
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402


def _mod(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


AL = _mod("alstats", "23_attack_level_stats.py")
detected, test_row, signflip_p, boot_ci = AL.detected, AL.test_row, AL.signflip_p, AL.boot_ci
RES = ZFL_ROOT / "results"
POINTS = ["at_0.5", "at_1.0", "at_2.0"]
NI_MARGIN = -1.0
NAME = {"H-B0": "Central", "H-B1": "Zone-Local", "H-M": "Split-Fusion", "H-Mfrozen": "Frozen-Fusion"}


def fmt_test(pt, new, ref, t):
    return (f"| {pt[3:]} FA/h | {new} vs {ref} | {t['diff']:+.1f} [{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | "
            f"{t['n_nonzero']} | {t['perm_p']:.4f} ({t['perm_kind']}) | {t['majority']['ref_only']}/"
            f"{t['majority']['new_only']}, {t['majority']['p']:.3f} | {t['pooled']['ref_only']}/"
            f"{t['pooled']['new_only']}, {t['pooled']['p']:.4f} |")


TEST_HEAD = ["| point | comparison | diff [95 % CI] | attacks with d != 0 | perm p | majority (ref/new, p) | "
             "pooled (ref/new, p) |", "|---|---|---|---|---|---|---|"]


def hai() -> None:
    runs = {int(f.stem.split("seed")[1]): json.loads(f.read_text(encoding="utf-8"))
            for f in sorted(RES.glob("hai_seed*.json"))}
    V = list(NAME)
    seeds = sorted(s for s, r in runs.items() if all(v in r["variants"] for v in V))
    if not seeds:
        print("HAI: no complete result file yet")
        return
    R = {s: runs[s]["variants"] for s in seeds}
    targets = {int(k): v for k, v in runs[seeds[0]]["targets"].items()}
    ids = sorted(p["attack"] for p in R[seeds[0]]["H-B0"]["per_attack"])
    multi = [i for i in ids if len(targets[i]) >= 2]
    out = {"seeds": seeds, "n_attacks": len(ids), "n_multi_process": len(multi), "detection": {}, "tests": [],
           "localisation": {}}
    L = ["# HAI 20.07 second plant (DESIGN 15.A, post-hoc, secondary)", "",
         f"Seeds {seeds}; {len(ids)} attacks ({len(multi)} target two or more processes); "
         f"{R[seeds[0]]['H-B0']['normal_test_hours']} h of scored test normal; d = 8.", "",
         "## Detected attacks (mean over seeds, min-max)", "",
         "| variant | code | 0.5 FA/h | 1 FA/h | 2 FA/h | on_share @1 | multi-process @1 | zone acc (default thr.) |",
         "|---|---|---|---|---|---|---|---|"]
    for v in V + [f"{x}-mean" for x in ("H-B1", "H-M", "H-Mfrozen")]:
        if v not in R[seeds[0]]:
            continue
        row = {}
        for pt in POINTS:
            x = [R[s][v][pt]["detected"] for s in seeds]
            row[pt] = {"mean": float(np.mean(x)), "min": min(x), "max": max(x)}
        on = [R[s][v]["at_1.0"].get("on_share") for s in seeds]
        on = [o for o in on if o is not None]
        mp = np.mean([len(set(detected(R[s][v], "at_1.0")) & set(multi)) for s in seeds])
        za = [R[s][v]["zone_accuracy"] for s in seeds if R[s][v]["zone_accuracy"] is not None]
        out["detection"][v] = row | {"on_share_1": float(np.mean(on)) if on else None, "multi_1": float(mp),
                                     "zone_accuracy": float(np.mean(za)) if za else None}
        base = v.replace("-mean", "")
        cells = " | ".join(f"{row[p]['mean']:.1f} ({row[p]['min']}-{row[p]['max']})" for p in POINTS)
        L.append(f"| {NAME[base]}{' (tag-mean)' if v.endswith('-mean') else ''} | {v} | {cells} | "
                 f"{np.mean(on) if on else float('nan'):.3f} | {mp:.1f} of {len(multi)} | "
                 f"{np.mean(za) if za else float('nan'):.2f} |")

    L += ["", "## Attack-level tests (DESIGN 11; secondary, uncorrected)", "", *TEST_HEAD]
    pairs = [("H-M", "H-B1"), ("H-M", "H-B0"), ("H-M", "H-Mfrozen")]
    for pt in POINTS:
        D = {v: np.array([[i in detected(R[s][v], pt) for i in ids] for s in seeds]) for v in V}
        for new, ref in pairs:
            t = {"point": pt, "new": new, "ref": ref, **test_row(D[new], D[ref])}
            out["tests"].append(t)
            L.append(fmt_test(pt, NAME[new], NAME[ref], t))
    k = {(t["point"], t["new"], t["ref"]): t for t in out["tests"]}
    fg, gr, ce = k[("at_1.0", "H-M", "H-B1")], k[("at_1.0", "H-M", "H-Mfrozen")], k[("at_1.0", "H-M", "H-B0")]
    out["reading_rule"] = {"fusion_gain_replicates": bool(fg["diff"] > 0 and fg["perm_p"] < 0.05),
                           "gradients_matter": bool(gr["diff"] > 0 and gr["perm_p"] < 0.05),
                           "m_vs_central": {"diff": ce["diff"], "ci95": ce["ci95"], "margin": NI_MARGIN}}
    rr = out["reading_rule"]
    L += ["", "## Reading rule (DESIGN 15.A7, fixed before the runs)", "",
          f"- Fusion gain (Split-Fusion vs Zone-Local, 1 FA/h): {fg['diff']:+.1f}, p = {fg['perm_p']:.4f} -> "
          f"**{'replicates' if rr['fusion_gain_replicates'] else 'does not replicate'} on HAI**.",
          f"- Gradients (Split-Fusion vs Frozen-Fusion, 1 FA/h): {gr['diff']:+.1f}, p = {gr['perm_p']:.4f} -> "
          f"**{'matter' if rr['gradients_matter'] else 'not shown to matter'}**.",
          f"- Split-Fusion vs Central (descriptive, no invariants on HAI): {ce['diff']:+.1f} "
          f"[{ce['ci95'][0]:+.1f}, {ce['ci95'][1]:+.1f}], margin {NI_MARGIN:+.0f} shown for reference only."]

    # DESIGN 15.D: the same table and tests under the monotone-branch rule (8.2); primary-rule verdicts unchanged
    MP = ["mono_0.5", "mono_1.0", "mono_2.0"]
    degenerate = {v: [s for s in seeds if (R[s][v]["at_1.0"].get("on_share") or 0) >= 0.99] for v in R[seeds[0]]}
    out["degenerate_primary_1"] = degenerate
    out["mono"] = {"detection": {}, "tests": []}
    L += ["", "## Monotone-branch rule (DESIGN 8.2, added in 15.D after the primary-rule results; secondary)", "",
          "Primary-rule points with on_share >= 0.99 at 1 FA/h (alarm on for all test normal): "
          + "; ".join(f"{v} seeds {d}" for v, d in degenerate.items() if d) + ".", "",
          "| variant | code | 0.5 FA/h | 1 FA/h | 2 FA/h | on_share @1 (mean, min-max) | multi-process @1 |",
          "|---|---|---|---|---|---|---|"]
    for v in V + [f"{x}-mean" for x in ("H-B1", "H-M", "H-Mfrozen")]:
        if v not in R[seeds[0]]:
            continue
        row = {}
        for pt in MP:
            x = [R[s][v][pt]["detected"] for s in seeds]
            row[pt] = {"mean": float(np.mean(x)), "min": min(x), "max": max(x)}
        on = [R[s][v]["mono_1.0"].get("on_share") for s in seeds]
        on = [o for o in on if o is not None]
        mp = np.mean([len(set(detected(R[s][v], "mono_1.0")) & set(multi)) for s in seeds])
        out["mono"]["detection"][v] = row | {"on_share_1": float(np.mean(on)) if on else None,
                                             "on_share_1_min": min(on) if on else None,
                                             "on_share_1_max": max(on) if on else None, "multi_1": float(mp)}
        base = v.replace("-mean", "")
        cells = " | ".join(f"{row[p]['mean']:.1f} ({row[p]['min']}-{row[p]['max']})" for p in MP)
        L.append(f"| {NAME[base]}{' (tag-mean)' if v.endswith('-mean') else ''} | {v} | {cells} | "
                 f"{np.mean(on):.3f} ({min(on):.3f}-{max(on):.3f}) | {mp:.1f} of {len(multi)} |")
    L += ["", *TEST_HEAD]
    for pt in MP:
        D = {v: np.array([[i in detected(R[s][v], pt) for i in ids] for s in seeds]) for v in V}
        for new, ref in pairs:
            t = {"point": pt, "new": new, "ref": ref, **test_row(D[new], D[ref])}
            out["mono"]["tests"].append(t)
            L.append(fmt_test(pt.replace("mono_", "at_"), NAME[new], NAME[ref], t).replace(" FA/h |", " FA/h (mono) |", 1))

    # localisation at the default threshold: share of seeds with the correct zone, per attack
    L += ["", "## Localisation against the target processes (default threshold; per attack, mean over seeds "
          "where the attack is detected)", "", "| variant | attacks scored | accuracy | vs Zone-Local [95 % CI] |",
          "|---|---|---|---|"]
    acc = {}
    for v in V:
        a = {}
        for i in ids:
            z = [p["zone_correct"] for s in seeds for p in R[s][v]["per_attack"]
                 if p["attack"] == i and p["zone_correct"] is not None]
            if z:
                a[i] = float(np.mean(z))
        acc[v] = a
    for v in V:
        both = sorted(set(acc[v]) & set(acc["H-B1"]))
        d = np.array([acc[v][i] - acc["H-B1"][i] for i in both])
        ci = boot_ci(d / max(1, len(d))) if len(d) and v != "H-B1" else None
        out["localisation"][v] = {"n": len(acc[v]), "accuracy": float(np.mean(list(acc[v].values()))) if acc[v] else None,
                                  "diff_vs_B1": float(d.mean()) if len(d) else None, "ci95": ci}
        L.append(f"| {NAME[v]} | {len(acc[v])} | {out['localisation'][v]['accuracy']:.2f} | "
                 + (f"{d.mean():+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}]" if ci else "-") + " |")
    L.append("")
    (RES / "hai_summary.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    (RES / "hai_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def partition() -> None:
    def load(label):
        return {int(f.stem.split("seed")[1]): json.loads(f.read_text(encoding="utf-8"))["variants"]
                for f in sorted(RES.glob(f"partition_{label}_seed*.json"))}
    stage = load("stage")
    rand = {r: load(f"R{r}") for r in range(1, 6)}
    seeds = sorted(stage)
    for r in rand:
        seeds = [s for s in seeds if s in rand[r] and f"M-R{r}" in rand[r][s]]
    rs = [r for r in rand if rand[r]]
    if not seeds or len(rs) < 5:
        print(f"partition: incomplete (seeds {seeds}, partitions {rs})")
        return
    ids = sorted(p["attack"] for p in stage[seeds[0]]["B1"]["per_attack"])

    def D(runs, v, pt):
        return np.array([[i in detected(runs[s][v], pt) for i in ids] for s in seeds])

    out = {"seeds": seeds, "partitions": rs, "n_attacks": len(ids), "detection": {}, "gain": [], "contrast": [],
           "b1": []}
    L = ["# Partition ablation, SWaT 2015 (DESIGN 15.B, post-hoc, secondary)", "",
         f"Seeds {seeds}; 36 scored attacks; learned scores only (no invariants); stage partition re-evaluated from "
         f"the saved B1 / M models; random partitions R1-R5 (numpy seed 1000 + r).", "",
         "## Detected attacks (mean over seeds)", "", "| partition | Zone-Local 0.5 / 1 / 2 | Split-Fusion 0.5 / 1 / 2 |",
         "|---|---|---|"]
    rows = [("stage", stage, "B1", "M")] + [(f"R{r}", rand[r], f"B1-R{r}", f"M-R{r}") for r in rs]
    for lab, runs, b, m in rows:
        cb = [np.mean([runs[s][b][pt]["detected"] for s in seeds]) for pt in POINTS]
        cm = [np.mean([runs[s][m][pt]["detected"] for s in seeds]) for pt in POINTS]
        out["detection"][lab] = {"B1": cb, "M": cm}
        L.append(f"| {lab} | {' / '.join(f'{x:.1f}' for x in cb)} | {' / '.join(f'{x:.1f}' for x in cm)} |")

    L += ["", "## Fusion gain per partition (Split-Fusion vs Zone-Local, attack-level tests)", "", *TEST_HEAD]
    for pt in POINTS:
        for lab, runs, b, m in rows:
            t = {"point": pt, "partition": lab, **test_row(D(runs, m, pt), D(runs, b, pt))}
            out["gain"].append(t)
            L.append(fmt_test(pt, f"M ({lab})", f"B1 ({lab})", t))

    L += ["", "## Partition contrast and zone-local loss", "",
          "| point | quantity | value [95 % CI] | attacks with d != 0 | perm p |", "|---|---|---|---|---|"]
    for pt in POINTS:
        g_stage = D(stage, "M", pt).mean(0) - D(stage, "B1", pt).mean(0)
        g_rand = np.mean([D(rand[r], f"M-R{r}", pt).mean(0) - D(rand[r], f"B1-R{r}", pt).mean(0) for r in rs], 0)
        for name, d in (("Delta = gain(stage) - mean gain(random)", g_stage - g_rand),
                        ("mean gain over random partitions", g_rand)):
            p, kind = signflip_p(d)
            ci = boot_ci(d)
            out["contrast"].append({"point": pt, "quantity": name, "value": float(d.sum()), "ci95": ci,
                                    "n_nonzero": int((d != 0).sum()), "perm_p": p})
            L.append(f"| {pt[3:]} FA/h | {name} | {d.sum():+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}] | {int((d != 0).sum())} | "
                     f"{p:.4f} ({kind}) |")
        b_r = np.mean([D(rand[r], f"B1-R{r}", pt).mean(0) for r in rs], 0)
        d = b_r - D(stage, "B1", pt).mean(0)
        p, kind = signflip_p(d)
        ci = boot_ci(d)
        out["b1"].append({"point": pt, "value": float(d.sum()), "ci95": ci, "perm_p": p})
        L.append(f"| {pt[3:]} FA/h | Zone-Local random - Zone-Local stage | {d.sum():+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}] | "
                 f"{int((d != 0).sum())} | {p:.4f} ({kind}) |")

    c = {(x["point"], x["quantity"]): x for x in out["contrast"]}
    delta = c[("at_1.0", "Delta = gain(stage) - mean gain(random)")]
    grand = c[("at_1.0", "mean gain over random partitions")]
    if delta["value"] > 0 and delta["perm_p"] < 0.05:
        verdict = "the zone partition matters"
    elif grand["value"] > 0 and grand["perm_p"] < 0.05 and delta["perm_p"] >= 0.05:
        verdict = "the fusion gain does not need the zone partition"
    else:
        verdict = "inconclusive"
    out["reading_rule"] = {"verdict": verdict, "delta": delta, "mean_random_gain": grand}
    # DESIGN 15.D item 5: does the monotone-branch rule select other points on SWaT?
    diff = [(lab, v, s, x) for lab, runs, b, m in rows for v in (b, m) for s in seeds for x in ("0.5", "1.0", "2.0")
            if runs[s][v][f"mono_{x}"]["detected"] != runs[s][v][f"at_{x}"]["detected"]]
    out["mono_differs"] = diff
    L += [f"- Monotone-branch rule (15.D): differs from the primary rule in {len(diff)} of "
          f"{len(rows) * 2 * len(seeds) * 3} variant-seed-point cases"
          + (f": {diff}" if diff else "") + "."]
    L += ["", "## Reading rule (DESIGN 15.B3, fixed before the runs)", "",
          f"- At 1 FA/h: Delta {delta['value']:+.2f} (p = {delta['perm_p']:.4f}); mean random-partition gain "
          f"{grand['value']:+.2f} (p = {grand['perm_p']:.4f}) -> **{verdict}**.", ""]
    (RES / "partition_summary.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    (RES / "partition_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    partition()
    hai()
