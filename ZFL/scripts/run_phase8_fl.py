"""Phase 8.3 (DESIGN 10) driver for the FL ablation, made for Colab (GPU) runs that may be cut off.

Jobs = (config, seed, level). Each job runs 11_horizontal.py for one level and writes
results/horizontal_p8<config>_seed<s>.json (local runs: config "L" -> horizontal_p8L_seed<s>.json), so
parallel notebooks working on different configs never write the same file. A job whose result keys are
already in its file is skipped, so a cut-off notebook is simply restarted.

  python scripts/run_phase8_fl.py --configs L,C0,C1,C4,C5      # notebook 1
  python scripts/run_phase8_fl.py --configs C2,C3              # notebook 2
  python scripts/run_phase8_fl.py --select                     # after all: C* per level, then C*-fedper
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ZFL = Path(__file__).resolve().parent.parent
RES = ZFL / "results"
SEEDS, LEVELS = (42, 43, 44, 45, 46), ("4", "16")
CONFIGS = ("C0", "C1", "C2", "C3", "C4", "C5")


def keys(conf: str, var: str, lev: str) -> list[str]:
    if var == "local":
        return [f"local-{lev}"]
    base = f"{var}{'' if conf == 'C0' else conf}"
    return [f"{base}{s}-{lev}" for s in (("", "@25", "@50") if conf == "C1" and var == "fed" else ("",))]


def done(path: Path, want: list[str]) -> bool:
    if not path.exists():
        return False
    have = json.loads(path.read_text())["variants"]
    return all(k in have for k in want)


def run(conf: str, var: str, seed: int, lev: str) -> None:
    tag = "L" if var == "local" else conf
    path = RES / f"horizontal_p8{tag}_seed{seed}.json"
    if var == "fedper":
        path = RES / f"horizontal_p8{conf}per_seed{seed}.json"
        tag = f"{conf}per"
    if done(path, keys(conf, var, lev)):
        print(f"skip {tag} s{seed} L{lev}", flush=True)
        return
    t0 = time.time()
    cmd = [sys.executable, str(ZFL / "scripts" / "11_horizontal.py"), "--seed", str(seed), "--levels", lev,
           "--variants", var, "--config", "C0" if var == "local" else conf, "--out", f"_p8{tag}"]
    log = ZFL / "logs" / f"p8fl_{tag}_s{seed}_L{lev}.log"
    with open(log, "w") as fh:
        rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=ZFL)
    print(f"{'ok' if rc == 0 else 'FAILED'} {tag} s{seed} L{lev} {time.time() - t0:.0f}s", flush=True)


def site_val(conf: str, lev: str) -> float:
    """Mean over seeds and zones of the 2015-site validation loss at the selected round (DESIGN 8.3)."""
    vals = []
    for s in SEEDS:
        r = json.loads((RES / f"horizontal_p8{conf}_seed{s}.json").read_text())["variants"][keys(conf, "fed", lev)[0]]
        for inf in r["train_info"].values():
            h = inf["history"]
            best = min(h, key=lambda x: x["fed_val"])
            vals.append(best["site_val"]["2015"])
    return float(np.mean(vals))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", default="L,C0,C1,C4,C5")
    ap.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    ap.add_argument("--select", action="store_true")
    a = ap.parse_args()
    seeds = [int(s) for s in a.seeds.split(",")]
    if a.select:
        sel = {}
        for lev in LEVELS:
            v = {c: site_val(c, lev) for c in CONFIGS}
            sel[lev] = {"best": min(v, key=v.get), "site_val_2015": v}
            print(lev, sel[lev], flush=True)
        (RES / "phase8_fl_selection.json").write_text(json.dumps(sel, indent=1))
        for s in seeds:
            for lev in LEVELS:
                run(sel[lev]["best"], "fedper", s, lev)
        return
    for conf in a.configs.split(","):
        for s in seeds:
            for lev in LEVELS:
                run("C0" if conf == "L" else conf, "local" if conf == "L" else "fed", s, lev)
    print("done", flush=True)


if __name__ == "__main__":
    main()
