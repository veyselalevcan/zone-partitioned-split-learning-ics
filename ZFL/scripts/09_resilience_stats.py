"""Phase 5 summary over seeds (RQ4, RQ5; H3, H4, H5 of DESIGN 5.5) from resilience_seed*.json.

R^2 is reported as the zone mean of per-tag R^2 clipped at 0 (a negative R^2 means the attacker does
no better than the tag mean, i.e. no reconstruction; unclipped means are dominated by tags that are
almost constant in the evaluation period, e.g. AIT401) and as the raw median over tags.

Usage:  python scripts/09_resilience_stats.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT  # noqa: E402


def r2(entry: dict) -> tuple[float, float]:
    v = np.array(list(entry["per_tag"].values()))
    return float(np.clip(v, 0, None).mean()), float(np.median(v))


def main(tag: str = "") -> None:
    runs = {int(f.stem.split("seed")[1]): json.loads(f.read_text())
            for f in sorted((ZFL_ROOT / "results").glob(f"resilience{tag}_seed*.json"))}
    seeds = sorted(runs)
    L = [f"# Phase 5: resilience and leakage of M+inv{tag} (seeds {seeds})", "",
         "Script `scripts/08_resilience.py`, summary `scripts/09_resilience_stats.py`. Detection = K1 + "
         "invariants at the 1 FA/h point of the operating curve (attack-period normal, DESIGN 5.5).", ""]
    if "d8" in runs[seeds[0]]:
        zones = list(runs[seeds[0]]["d8"])
        L = d8_d9(runs, seeds, zones, L)
    else:                                           # Phase 8.4 (d = 16): only D10 was run
        zones = list(runs[seeds[0]]["d10"]["r2"]["0"])
    L = d10(runs, seeds, zones, L)
    (ZFL_ROOT / "results" / f"resilience{tag}_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def d8_d9(runs: dict, seeds: list[int], zones: list[str], L: list[str]) -> list[str]:
    L += ["## D8 single-zone dropout (RQ4a, H3)", "",
         "| zone offline | " + " | ".join(f"s{s}: detected / lost / only-in-zone" for s in seeds) + " | H3 |",
         "|---" * (len(seeds) + 2) + "|"]
    L.append("| none (full) | " + " | ".join(f"{len(runs[s]['full']['detected_1fa'])} / – / –" for s in seeds) + " | |")
    h3 = []
    for z in zones:
        cells = []
        for s in seeds:
            d = runs[s]["d8"][z]
            cells.append(f"{d['detected_1fa']} / {len(d['lost'])} {d['lost']} / {len(d['evidence_only_in_zone'])}")
            h3.append(d["H3"])
        L.append(f"| {z} | " + " | ".join(cells) + f" | {sum(runs[s]['d8'][z]['H3'] for s in seeds)}/{len(seeds)} |")
    L += ["", f"H3 holds in {sum(h3)} of {len(h3)} zone×seed cases. Lost attacks not explained by the "
          "only-in-zone bound: " + "; ".join(f"s{s} {z} {runs[s]['d8'][z]['lost_not_explained']}"
                                              for s in seeds for z in zones if runs[s]["d8"][z]["lost_not_explained"]), ""]

    L += ["## D9 falsified zone (RQ4b, H4)", "",
          "| seed | case 1 spoofing: c_z first | case 2 replay: c_z first | replay: detected full -> replay |",
          "|---|---|---|---|"]
    for s in seeds:
        d = runs[s]["d9"]
        n1, n2 = len(d["case1_spoofing"]), sum("skipped" not in x for x in d["case2_replay"].values())
        L.append(f"| {s} | {d['case1_c_first_share']:.2f} (n {n1}) | {d['case2_c_first_share']:.2f} (n {n2}) | "
                 f"{d['case2_detected_full']} -> {d['case2_detected_replay']} |")
    c1 = np.mean([runs[s]["d9"]["case1_c_first_share"] for s in seeds])
    c2 = np.mean([runs[s]["d9"]["case2_c_first_share"] for s in seeds])
    L += ["", f"Mean share ranked first: case 1 {c1:.2f}, case 2 {c2:.2f} (H4 needs >= 0.70: "
          f"**{'met' if min(c1, c2) >= 0.7 else 'not met'}**).", ""]
    return L


def d10(runs: dict, seeds: list[int], zones: list[str], L: list[str]) -> list[str]:
    L += ["## D10 embedding inversion (RQ5, H5)", "",
          "Zone mean R^2 (per tag clipped at 0) / median raw R^2, attacker with 100 % of train normal; "
          "mean ± sd over seeds. Detection at 1 FA/h with noise.", "",
          "| noise k | " + " | ".join(zones) + " | 10 % attacker, max zone | detected (lost) per seed |",
          "|---" * (len(zones) + 3) + "|"]
    for k in runs[seeds[0]]["d10"]["r2"]:
        cells = []
        for z in zones:
            m = np.array([r2(runs[s]["d10"]["r2"][k][z]["100%"]) for s in seeds])
            cells.append(f"{m[:, 0].mean():.2f} ± {m[:, 0].std():.2f} / {m[:, 1].mean():.2f}")
        mx10 = np.mean([max(r2(runs[s]["d10"]["r2"][k][z]["10%"])[0] for z in zones) for s in seeds])
        det = " ".join(f"{len(runs[s]['full']['detected_1fa'])}" if k == "0" else
                       f"{runs[s]['d10']['noise'][k]['detected_1fa']}({len(runs[s]['d10']['noise'][k]['lost'])})"
                       for s in seeds)
        L.append(f"| {k} | " + " | ".join(cells) + f" | {mx10:.2f} | {det} |")
    ok = []
    for k in runs[seeds[0]]["d10"]["r2"]:
        r_ok = all(r2(runs[s]["d10"]["r2"][k][z]["100%"])[0] <= 0.5 for s in seeds for z in zones)
        d_ok = k == "0" or all(len(runs[s]["d10"]["noise"][k]["lost"]) <= 1 for s in seeds)
        if r_ok and d_ok:
            ok.append(k)
    return L + ["", f"H5 (every zone mean R^2 <= 0.5, <= 1 attack lost): "
                    f"**{'met at k = ' + ok[0] if ok else 'not met'}**.", ""]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
