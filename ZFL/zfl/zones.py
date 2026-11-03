"""Zone partition and access to GRAD-RL (imported from ../GRAD-RL, not copied)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ZFL_ROOT = Path(__file__).resolve().parent.parent
GRAD_RL_ROOT = ZFL_ROOT.parent / "GRAD-RL"
if str(GRAD_RL_ROOT) not in sys.path:
    sys.path.insert(0, str(GRAD_RL_ROOT))

from gradrl.config import Config, load_config  # noqa: E402


def load_zone_config(name: str = "swat") -> dict:
    with open(ZFL_ROOT / "configs" / f"zones_{name}.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def grad_rl_config(zcfg: dict) -> Config:
    return load_config(str((ZFL_ROOT / zcfg["grad_rl_config"]).resolve()))


def stage_of(tag: str) -> int:
    m = re.search(r"(\d)\d\d", tag)
    if not m:
        raise ValueError(f"no stage digit in tag {tag!r}")
    return int(m.group(1))


def zone_of(tag: str, zcfg: dict) -> str:
    s = stage_of(tag)
    for z, spec in zcfg["zones"].items():
        if s in spec["stages"]:
            return z
    raise ValueError(f"tag {tag!r} (stage {s}) is in no zone")


def partition(features: list[str], zcfg: dict) -> dict[str, list[str]]:
    """Zone -> tags, in the order of `features`."""
    out: dict[str, list[str]] = {z: [] for z in zcfg["zones"]}
    for f in features:
        out[zone_of(f, zcfg)].append(f)
    return out


def is_actuator(tag: str) -> bool:
    return bool(re.match(r"^(P|MV|UV)\d", tag))
