"""Clock-skew sensitivity (DESIGN.md 12): saved models, zones misaligned by a few seconds, evaluation only.

Usage:  python scripts/25_clock_skew.py --seed 42 --lag 2      # one run -> results/clock_skew_seed42_L2.json
        python scripts/25_clock_skew.py --summary               # tests -> results/clock_skew_summary.{md,json}
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zfl.zones import ZFL_ROOT, grad_rl_config, load_zone_config, partition, zone_of  # noqa: E402

from gradrl.data import build_dataset, load_swat_attacks  # noqa: E402
from gradrl.invariants import InvariantSet  # noqa: E402
from gradrl.k1_detector import K1Detector  # noqa: E402
from gradrl.k3_graph import Topology  # noqa: E402

from zfl.baselines import evaluate, k1_inputs, zone_ratios  # noqa: E402
from zfl.vertical import VerticalDetector, vertical_scores  # noqa: E402

LAGS = (2, 10)
SEEDS = (42, 43, 44, 45, 46)
POINTS = ("at_0.5", "at_1.0", "at_2.0")
KEEP = ("detected", "attacks", "fa_per_hour", "window_fpr", "zone_accuracy", "median_mttd_s") + POINTS


def log(msg: str, t0: float) -> None:
    print(f"[{time.time() - t0:6.0f}s] {msg}", flush=True)


def offsets_for(zones: list[str], lag: int, seed: int) -> dict[str, int]:
    rng = np.random.default_rng(10_000 + 100 * lag + seed)
    return {z: int(o) for z, o in zip(zones, rng.integers(0, lag + 1, size=len(zones)))}


def apply_skew(ds, zone_of_f: dict, offs: dict[str, int]) -> None:
    """In place: x_z(t) <- x_z(t - o_z) inside each contiguous split segment of rows."""
    split = ds.frame["_split"].to_numpy()
    cut = np.flatnonzero(split[1:] != split[:-1]) + 1
    bounds = list(zip(np.r_[0, cut], np.r_[cut, len(split)]))
    for z, o in offs.items():
        if o <= 0:
            continue
        cols = [i for i, f in enumerate(ds.features) if zone_of_f.get(f) == z]
        for arr in (ds.X, ds.Xs):
            for a, b in bounds:
                if b - a <= o:
                    continue
                first = arr[a, cols].copy()
                arr[a + o:b, cols] = arr[a:b - o, cols].copy()
                arr[a:a + o, cols] = first


def compact(r: dict) -> dict:
    out = {k: r[k] for k in KEEP if k in r}
    for p in POINTS:
        out[p] = {k: r[p].get(k) for k in ("m", "detected", "detected_ids", "fa_per_hour", "on_share")}
    return out


def run(seed: int, lag: int) -> None:
    t0 = time.time()
    zcfg = load_zone_config("swat")
    cfg = grad_rl_config(zcfg)
    ds = build_dataset(cfg)
    idx_all = k1_inputs(ds, set(cfg["k1"].get("exclude_features", [])))
    zone_tags = partition([ds.features[i] for i in idx_all], zcfg)
    names = list(zone_tags)
    zone_of_f = {f: zone_of(f, zcfg) for f in ds.features}
    asset_of_f = Topology(cfg.resolve(cfg["k3"]["knowledge_dir"]) / "topology.yaml").feature_asset

    # invariants fitted on synchronised train / val normal, before the skew (DESIGN 12)
    inv = InvariantSet(cfg.resolve(cfg["invariants"]), ds.features)
    rs, rc = ds.frame["_split"].to_numpy(), ds.frame["_cls"].to_numpy()
    inv.fit(ds.X[(rs == "train") & (rc == "Normal")], ds.X[(rs == "val") & (rc == "Normal")])
    local = []
    for d in inv.inv:
        tags = d.get("actuators", []) + [d[k] for k in ("flow", "level", "actuator", "sensor") if d.get(k)] \
            + d.get("inflow", []) + d.get("outflow", [])
        local.append(len({zone_of_f[t] for t in tags}) == 1)
    local = np.array(local)

    offs = offsets_for(names, lag, seed)
    unzoned = [f for f in ds.features if zone_of_f.get(f) not in offs]
    apply_skew(ds, zone_of_f, offs)
    log(f"seed {seed}, L {lag}: offsets {offs}; features without zone (not shifted): {len(unzoned)}", t0)
    flags = inv.evaluate(ds.X)[ds.end]
    attacks = load_swat_attacks(cfg)
    pers = cfg["k1"]["persistence"]
    art = ZFL_ROOT / "artifacts"
    res = {"seed": seed, "lag": lag, "offsets": offs, "unshifted_features": unzoned, "variants": {}}

    b0 = K1Detector.load(art / "B0" / f"seed{seed}" / "central")
    R, top = zone_ratios(ds, [("all", b0)])
    res["variants"]["B0"] = compact(evaluate(ds, R, top, ["all"], flags, zone_of_f, asset_of_f, attacks, pers))
    log("B0 evaluated", t0)
    dets = [(z, K1Detector.load(art / "B1" / f"seed{seed}" / z)) for z in names]
    R, top = zone_ratios(ds, dets)
    res["variants"]["B1"] = compact(evaluate(ds, R, top, names, flags[:, local], zone_of_f, asset_of_f, attacks, pers))
    res["variants"]["B2"] = compact(evaluate(ds, R, top, names, flags, zone_of_f, asset_of_f, attacks, pers))
    del R, top, dets
    log("B1/B2 evaluated", t0)
    v = VerticalDetector.load(art / "M" / f"seed{seed}")
    R, _, top = vertical_scores(ds, v)
    dz = names + names
    res["variants"]["M"] = compact(evaluate(ds, R, top, dz, flags[:, local], zone_of_f, asset_of_f, attacks, pers))
    res["variants"]["M+inv"] = compact(evaluate(ds, R, top, dz, flags, zone_of_f, asset_of_f, attacks, pers))
    log("M / M+inv evaluated", t0)
    for k, r in res["variants"].items():
        log(f"{k}: @0.5/1/2 FA/h {r['at_0.5']['detected']}/{r['at_1.0']['detected']}/{r['at_2.0']['detected']}", t0)
    (ZFL_ROOT / "results" / f"clock_skew_seed{seed}_L{lag}.json").write_text(json.dumps(res, indent=1),
                                                                             encoding="utf-8")


def summary() -> None:
    spec = importlib.util.spec_from_file_location("als", Path(__file__).with_name("23_attack_level_stats.py"))
    als = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(als)
    rdir = ZFL_ROOT / "results"
    base = {}
    for s in SEEDS:
        base[s] = {**json.loads((rdir / f"baselines_seed{s}.json").read_text(encoding="utf-8"))["variants"],
                   **json.loads((rdir / f"vertical_seed{s}.json").read_text(encoding="utf-8"))["variants"]}
    ids = sorted(p["attack"] for p in base[SEEDS[0]]["B0"]["per_attack"])
    variants = ("B0", "B1", "B2", "M", "M+inv")

    def mat(runs: dict, v: str, pt: str) -> np.ndarray:
        return np.array([[i in set(runs[s][v][pt]["detected_ids"]) for i in ids] for s in SEEDS])

    out = {"seeds": list(SEEDS), "lags": {}, "noninferiority": {}}
    lines = ["# Clock-skew sensitivity (DESIGN 12), SWaT 2015, d = 8", "",
             "Zone z delayed by o_z in {0..L} s (drawn per seed); same offsets for every variant; saved models.",
             "Tests: attack-level sign-flip permutation (perm), bootstrap 95 % CI, pooled McNemar.", ""]
    for lag in LAGS:
        files = {s: rdir / f"clock_skew_seed{s}_L{lag}.json" for s in SEEDS}
        missing = [s for s, f in files.items() if not f.exists()]
        if missing:
            lines += [f"## L = {lag} s: missing seeds {missing}", ""]
            continue
        sk = {s: json.loads(f.read_text(encoding="utf-8")) for s, f in files.items()}
        runs = {s: sk[s]["variants"] for s in SEEDS}
        out["lags"][lag] = {"offsets": {s: sk[s]["offsets"] for s in SEEDS}, "tests": []}
        lines += [f"## L = {lag} s", "", "Offsets per seed: " + "; ".join(
            f"{s}: " + ", ".join(f"{z} {o}" for z, o in sk[s]["offsets"].items()) for s in SEEDS), "",
            "| point | variant | L = 0 | skewed | diff [95 % CI] | perm p | pooled (ref/new, p) | on_share skewed |",
            "|---|---|---|---|---|---|---|---|"]
        for pt in POINTS:
            for v in variants:
                a, b = mat(base, v, pt), mat(runs, v, pt)
                t = als.test_row(b, a)
                ons = [runs[s][v][pt]["on_share"] for s in SEEDS if runs[s][v][pt]["on_share"] is not None]
                out["lags"][lag]["tests"].append({"kind": "vs_sync", "point": pt, "variant": v, **t,
                                                  "sync_mean": float(a.sum(1).mean()), "skew_mean": float(b.sum(1).mean())})
                lines.append(f"| {pt[3:]} FA/h | {v} | {a.sum(1).mean():.1f} | {b.sum(1).mean():.1f} | {t['diff']:+.1f} "
                             f"[{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] | {t['perm_p']:.4f} | "
                             f"{t['pooled']['ref_only']}/{t['pooled']['new_only']}, {t['pooled']['p']:.4f} | "
                             f"{(np.mean(ons) if ons else float('nan')):.3f} |")
        lines += ["", "| point | comparison under skew | diff [95 % CI] | perm p | pooled (ref/new, p) |", "|---|---|---|---|---|"]
        for pt in POINTS:
            for new, ref in (("M+inv", "B0"), ("M", "B1"), ("M+inv", "B2")):
                t = als.test_row(mat(runs, new, pt), mat(runs, ref, pt))
                out["lags"][lag]["tests"].append({"kind": "between", "point": pt, "new": new, "ref": ref, **t})
                lines.append(f"| {pt[3:]} FA/h | {new} vs {ref} | {t['diff']:+.1f} [{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}] "
                             f"| {t['perm_p']:.4f} | {t['pooled']['ref_only']}/{t['pooled']['new_only']}, {t['pooled']['p']:.4f} |")
                if new == "M+inv" and ref == "B0" and pt == "at_1.0":
                    holds = t["ci95"][0] > -1.0
                    out["noninferiority"][lag] = {"ci_low": t["ci95"][0], "holds": holds}
        ni = out["noninferiority"].get(lag)
        lines += ["", f"Reading rule (DESIGN 12): M+inv vs B0 at 1 FA/h, CI low {ni['ci_low']:+.1f} vs margin -1 -> "
                  f"{'non-inferior' if ni['holds'] else 'non-inferiority not shown'}.", ""]
    (rdir / "clock_skew_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (rdir / "clock_skew_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--lag", type=int, default=2)
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    summary() if a.summary else run(a.seed, a.lag)
