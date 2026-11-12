"""Statistics of the encoder-family robustness check (DESIGN.md 14.4, 14.5). Post-hoc, secondary.

Reads results/transformer_seed<s>.json (script 28) and, for the descriptive across-family comparison,
the LSTM results/baselines_seed<s>.json and vertical_seed<s>.json of the same seeds. Trains nothing.

Within family (attack-level tests of DESIGN 11): M-T vs B1-T, M+inv-T vs B0-T, M+inv-T vs B2-T at
0.5 / 1 / 2 FA/h. Reading rule (14.4, fixed before the runs):
  fusion gain replicates      M-T - B1-T at 1 FA/h > 0 and attack-level permutation p < 0.05
  non-inferiority replicates  95 % CI low of M+inv-T - B0-T at 1 FA/h > -1
Across family (descriptive): each -T variant vs its LSTM counterpart at 1 FA/h, mean and range over seeds.
Communication (14.5): split-learning training traffic with the per-epoch count of 19_comm_cost.py.

Usage:  python scripts/29_transformer_stats.py   -> results/transformer_summary.{md,json}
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
detected, test_row = AL.detected, AL.test_row

RES = ZFL_ROOT / "results"
POINTS = ["at_0.5", "at_1.0", "at_2.0"]
PAIRS = [("M-T", "B1-T"), ("M+inv-T", "B0-T"), ("M+inv-T", "B2-T")]
VARIANTS = ["B0-T", "B1-T", "B2-T", "M-T", "M+inv-T"]
NI_MARGIN = -1.0
DISP = {"B0": "Central", "B1": "Zone-Local", "B2": "Zone-Local+Inv", "M": "Split-Fusion", "M+inv": "Split-Fusion+Inv"}


def disp(v: str) -> str:
    return DISP[v[:-2]] + "-T" if v.endswith("-T") else DISP[v]


def main() -> None:
    T = {int(f.stem.split("seed")[1]): json.loads(f.read_text(encoding="utf-8"))
         for f in sorted(RES.glob("transformer_seed*.json"))}
    seeds = sorted(s for s, r in T.items() if all(v in r["variants"] for v in VARIANTS))
    if not seeds:
        sys.exit("no complete transformer_seed*.json")
    LS = {}
    for s in seeds:
        b, v = RES / f"baselines_seed{s}.json", RES / f"vertical_seed{s}.json"
        LS[s] = {**json.loads(b.read_text(encoding="utf-8"))["variants"],
                 **json.loads(v.read_text(encoding="utf-8"))["variants"]}
    ids = sorted(p["attack"] for p in T[seeds[0]]["variants"]["B0-T"]["per_attack"])
    out = {"seeds": seeds, "n_attacks": len(ids), "detection": {}, "tests": [], "across": {}, "training": {}}

    L = ["# Encoder-family robustness: Transformer AE (DESIGN 14, post-hoc, secondary), SWaT 2015", "",
         f"Seeds {seeds}; 36 scored attacks; operating points by the primary rule; d = 8 zone embeddings.", "",
         "## Detected attacks (mean over seeds, min-max)", "",
         "| variant | code | 0.5 FA/h | 1 FA/h | 2 FA/h | on_share @1 | -mean @1 FA/h |", "|---|---|---|---|---|---|---|"]
    for v in VARIANTS:
        row = {}
        for pt in POINTS:
            x = [T[s]["variants"][v][pt]["detected"] for s in seeds]
            row[pt] = {"mean": float(np.mean(x)), "min": min(x), "max": max(x)}
        on = [T[s]["variants"][v]["at_1.0"].get("on_share") for s in seeds]
        on = [o for o in on if o is not None]
        mean_v = f"{v}-mean" if f"{v}-mean" in T[seeds[0]]["variants"] else None
        mm = [T[s]["variants"][mean_v]["at_1.0"]["detected"] for s in seeds] if mean_v else []
        out["detection"][v] = row | {"on_share_1": float(np.mean(on)) if on else None,
                                     "mean_agg_1": float(np.mean(mm)) if mm else None}
        cells = " | ".join(f"{row[p]['mean']:.1f} ({row[p]['min']}-{row[p]['max']})" for p in POINTS)
        on_s = f"{np.mean(on):.3f}" if on else "-"
        mm_s = f"{np.mean(mm):.1f}" if mm else "-"
        L.append(f"| {disp(v)} | {v} | {cells} | {on_s} | {mm_s} |")

    L += ["", "## Within family: attack-level tests (DESIGN 11 tests; secondary, uncorrected)", "",
          "| point | comparison | diff [95 % CI] | attacks with d != 0 | perm p | majority (ref/new, p) | pooled (ref/new, p) |",
          "|---|---|---|---|---|---|---|"]
    for pt in POINTS:
        D = {v: np.array([[i in detected(T[s]["variants"][v], pt) for i in ids] for s in seeds]) for v in VARIANTS}
        for new, ref in PAIRS:
            t = {"point": pt, "new": new, "ref": ref, **test_row(D[new], D[ref])}
            out["tests"].append(t)
            L.append(f"| {pt[3:]} FA/h | {disp(new)} vs {disp(ref)} | {t['diff']:+.1f} "
                     f"[{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | {t['n_nonzero']} | {t['perm_p']:.4f} ({t['perm_kind']}) | "
                     f"{t['majority']['ref_only']}/{t['majority']['new_only']}, {t['majority']['p']:.3f} | "
                     f"{t['pooled']['ref_only']}/{t['pooled']['new_only']}, {t['pooled']['p']:.4f} |")

    k = {(t["point"], t["new"], t["ref"]): t for t in out["tests"]}
    fg, ni = k[("at_1.0", "M-T", "B1-T")], k[("at_1.0", "M+inv-T", "B0-T")]
    fusion = fg["diff"] > 0 and fg["perm_p"] < 0.05
    nonin = ni["ci95"][0] > NI_MARGIN
    out["reading_rule"] = {"fusion_gain_replicates": bool(fusion), "fusion_diff": fg["diff"], "fusion_perm_p": fg["perm_p"],
                           "noninferiority_replicates": bool(nonin), "ni_diff": ni["diff"], "ni_ci_low": ni["ci95"][0],
                           "margin": NI_MARGIN}
    L += ["", "## Reading rule (DESIGN 14.4, fixed before the runs)", "",
          f"- Fusion gain (Split-Fusion-T vs Zone-Local-T, 1 FA/h): diff {fg['diff']:+.1f}, permutation p = "
          f"{fg['perm_p']:.4f} -> **{'replicates' if fusion else 'does not replicate'}**.",
          f"- Non-inferiority (Split-Fusion+Inv-T vs Central-T, 1 FA/h, margin {NI_MARGIN:+.0f}): diff {ni['diff']:+.1f}, "
          f"CI [{ni['ci95'][0]:+.1f}, {ni['ci95'][1]:+.1f}] -> **{'replicates' if nonin else 'does not replicate'}**.", ""]

    L += ["## Across family at 1 FA/h (descriptive only; no claim that one family is better)", "",
          "| variant | LSTM mean (min-max) | Transformer mean (min-max) | T - LSTM per seed |", "|---|---|---|---|"]
    for v in VARIANTS:
        base = v[:-2]
        a = [LS[s][base]["at_1.0"]["detected"] for s in seeds]
        b = [T[s]["variants"][v]["at_1.0"]["detected"] for s in seeds]
        out["across"][v] = {"lstm": a, "transformer": b}
        L.append(f"| {DISP[base]} | {np.mean(a):.1f} ({min(a)}-{max(a)}) | {np.mean(b):.1f} ({min(b)}-{max(b)}) | "
                 f"{', '.join(f'{y - x:+d}' for x, y in zip(a, b))} |")

    L += ["", "## Training (epochs run incl. 5 maintenance epochs; fallback lr per DESIGN 14.1)", "",
          "| model | epochs per seed | s per seed (mean) | fallback used |", "|---|---|---|---|"]
    keys = sorted({k for s in seeds for k in T[s]["training"]})
    for m in keys:
        rows = [T[s]["training"][m] for s in seeds if m in T[s]["training"]]
        fb = [s for s in seeds if T[s]["training"].get(m, {}).get("fallback_lr")]
        out["training"][m] = {"epochs": [r["epochs"] for r in rows], "seconds": [r["seconds"] for r in rows],
                              "fallback_seeds": fb}
        L.append(f"| {m} | {', '.join(str(r['epochs']) for r in rows)} | {np.mean([r['seconds'] for r in rows]):.0f} | "
                 f"{', '.join(map(str, fb)) or 'none'} |")

    cc = RES / "comm_cost.json"
    if cc.exists() and "M-T" in out["training"]:
        c = json.loads(cc.read_text(encoding="utf-8"))
        per_epoch = c["training_bytes"]["M"]["bytes_per_epoch"]
        ep_t, ep_l = out["training"]["M-T"]["epochs"], c["training_bytes"]["M"]["epochs"]
        out["comm"] = {"bytes_per_epoch": per_epoch, "M-T_mean": float(np.mean(ep_t) * per_epoch),
                       "M_mean": float(np.mean(ep_l) * per_epoch)}
        L += ["", "## Communication (DESIGN 14.5)", "",
              "Operation is unchanged (h_z is still 8 floats per zone per second). Split-learning training traffic "
              f"(19_comm_cost.py count, {per_epoch / 1e6:.1f} MB per epoch): Split-Fusion-T "
              f"{out['comm']['M-T_mean'] / 1e6:.0f} MB per run (epochs {ep_t}) vs Split-Fusion (LSTM) "
              f"{out['comm']['M_mean'] / 1e6:.0f} MB (epochs {ep_l})."]
    L.append("")
    (RES / "transformer_summary.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    (RES / "transformer_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
