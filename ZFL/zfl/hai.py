"""HAI 20.07 as a GRAD-RL Dataset for the second-plant check (DESIGN.md 15.A).

Official release files only (train1/train2/test1/test2, ';'-separated, 1 Hz, no gaps). Tags: the 59 process
tags (P1_..P4_) minus those constant in train (15.A1: 51 tags). Splits per 15.A1: each training file is one
block, its last 15 % (chronological) = val, the rest = train; the 2 labelled attack segments of train2 and
the 900 s after each are excluded (split 'excluded'). Test files = test; label segments of `attack` = attacks
(ids in time order over test1 then test2); normal rows within 900 s after an attack = grace (not scored).
No start-up skip and no recalibration window.

Zones (15.A2): ZB = P1 boiler, ZT = P2 turbine, ZW = P3 water treatment, ZH = P4 HIL simulator.
Target processes per attack (15.A3) come from attack_P1..attack_P3.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

from gradrl.data import NORMAL, Dataset, RobustScaler

# HAI 20.07 release folder: env ZFL_HAI, else <ZFL_DATA>/hai-20.07, default ../data/hai-20.07 next to the repository.
DATA = Path(os.environ.get("ZFL_HAI",
                           Path(os.environ.get("ZFL_DATA", Path(__file__).resolve().parents[3] / "data")) / "hai-20.07"))
TRAIN_FILES, TEST_FILES = ("train1.csv", "train2.csv"), ("test1.csv", "test2.csv")
NORMAL_TRAIN, GRACE_S = 0.85, 900
ZONE = {"P1": "ZB", "P2": "ZT", "P3": "ZW", "P4": "ZH"}
PROC = ("P1", "P2", "P3")


def zone_of(tag: str) -> str:
    return ZONE[tag.split("_")[0]]


def _read(name: str, cols: list[str] | None = None) -> pd.DataFrame:
    """Read one release file; tags as float32, only `cols` (+ time and labels) when given (low memory)."""
    head = [c.strip() for c in pd.read_csv(DATA / name, sep=";", nrows=0).columns]
    tags = [c for c in head if c.split("_")[0] in ZONE] if cols is None else cols
    use = ["time", "attack", *[f"attack_{p}" for p in PROC if f"attack_{p}" in head], *tags]
    df = pd.read_csv(DATA / name, sep=";", usecols=use, dtype={c: np.float32 for c in tags})
    df.columns = df.columns.str.strip()
    return df


def _segments(a: np.ndarray) -> list[tuple[int, int]]:
    s = np.flatnonzero(np.diff(np.r_[0, a.astype(int), 0]))
    return list(zip(s[::2], s[1::2]))


def load_frame() -> tuple[pd.DataFrame, list[str], dict[int, list[str]]]:
    """Frame with meta columns (_t, _file, _split, _cls, _attack, _block), kept tags, target zones per attack."""
    blocks = 0
    lo = hi = None                                      # per-tag min / max over the training files
    for name in TRAIN_FILES:
        d = _read(name)
        tags_all = [c for c in d.columns if c.split("_")[0] in ZONE]
        mn, mx = d[tags_all].min(), d[tags_all].max()
        lo, hi = (mn, mx) if lo is None else (np.minimum(lo, mn), np.maximum(hi, mx))
        del d
    keep = [c for c in tags_all if lo[c] != hi[c]]
    out, targets, aid_next = [], {}, 1
    for name in TRAIN_FILES + TEST_FILES:
        d = _read(name, keep)
        f = d[keep].copy()
        t =pd.to_datetime(d["time"]).to_numpy()
        a = d["attack"].to_numpy().astype(bool)
        n = len(d)
        split = np.empty(n, dtype=object)
        aid = np.full(n, -1)
        if name in TRAIN_FILES:
            cut = int(n * NORMAL_TRAIN)
            split[:cut], split[cut:] = "train", "val"
            for s, e in _segments(a):                       # labelled attacks inside train2: excluded
                g = (t >= t[s]) & (t <= t[e - 1] + np.timedelta64(GRACE_S, "s"))
                split[g] = "excluded"
        else:
            split[:] = "test"
            for s, e in _segments(a):
                aid[s:e] = aid_next
                targets[aid_next] = [ZONE[p] for p in PROC if d[f"attack_{p}"].iloc[s:e].any()]
                aid_next += 1
                g = (t > t[e - 1]) & (t <= t[e - 1] + np.timedelta64(GRACE_S, "s")) & ~a
                split[g & (split == "test")] = "grace"
        f["_t"] = t
        f["_file"] = name
        f["_split"] = split
        f["_attack"] = aid
        f["_cls"] = np.where(a, "attack", NORMAL)
        f["_block"] = blocks
        blocks += 1
        out.append(f)
        del d
    df = pd.concat(out, ignore_index=True)
    del out
    return df, keep, targets


def attacks_of(df: pd.DataFrame, targets: dict[int, list[str]], keep: list[str]) -> list[dict]:
    """Attack dicts for zfl.baselines.evaluate; `points` = one tag of each target zone (zone localisation)."""
    rep = {}
    for tg in keep:
        rep.setdefault(zone_of(tg), tg)
    out = []
    for aid in sorted(set(df["_attack"]) - {-1}):
        t = df.loc[df["_attack"] == aid, "_t"]
        out.append({"id": int(aid), "start": t.iloc[0], "end": t.iloc[-1],
                    "points": [rep[z] for z in targets[aid] if z in rep], "technique": "attack",
                    "targets": targets[aid]})
    return out


def build_dataset(cfg, df: pd.DataFrame, feats: list[str]) -> Dataset:
    """GRAD-RL Dataset with the window / scaler settings of `cfg` (the SWaT GRAD-RL config), as zfl.wadi."""
    X = df[feats].to_numpy(np.float32)
    df = df.drop(columns=feats)
    row_split = df["_split"].to_numpy()
    trn = (df["_cls"].to_numpy() == NORMAL) & (row_split == "train")
    spans = np.maximum(np.percentile(X[trn], 99.9, 0) - np.percentile(X[trn], 0.1, 0), 1.0)
    sc = cfg["scaler"]
    scaler = RobustScaler.fit(X[trn], spans, sc["floor_fraction_of_span"], sc["clip"])
    Xs = scaler.transform(X)
    T = int(cfg["window"]["length"])
    block = df["_block"].to_numpy()
    ends = np.arange(T - 1, len(df))
    ok = (block[ends - T + 1] == block[ends]) & (row_split[ends - T + 1] == row_split[ends]) \
        & (row_split[ends] != "excluded")
    ends = ends[ok]
    return Dataset(cfg=cfg, frame=df, features=feats, X=X, Xs=Xs, scaler=scaler, end=ends,
                   split=row_split[ends].astype(str), cls=df["_cls"].to_numpy()[ends].astype(str),
                   episode=block[ends], attack=df["_attack"].to_numpy()[ends], classes=[NORMAL])
