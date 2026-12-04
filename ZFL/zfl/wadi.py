"""WADI A1 (2017, iTrust 2019 release) as a GRAD-RL Dataset for the vertical case study (DESIGN.md D11, WADI protocol).

Files (DATA_INVENTORY A3): WADI_14days_new.csv (normal, unstable days 29/9-2/10 removed by iTrust) and
WADI_attackdataLABLE.csv (2 attack days, per-row label, -1 = attack). The Time column lost its hours
(Excel mm:ss), so time = first date + (Row - 1) s; the removed rows leave a gap in Row, which ends a
block. Kept tags: stage tags (1_, 2_, 2A_, 2B_, 3_) that are not constant or all-NaN in normal, without
the FQ totalisers (cumulative counters, never stationary). Values are float32, NaN forward-filled.

Splits as the SWaT protocol: first 6 h of normal skipped (start-up), normal 85 % train / 15 % val
(chronological), attack-file rows = test; label segments = attacks (ids 1..n in time order); normal
rows within 900 s after an attack = grace (not scored). No recalibration window.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

from gradrl.data import NORMAL, Dataset, RobustScaler

# Data folder: env ZFL_DATA, default ../data next to the repository (same folder as GRAD-RL/configs/swat.yaml).
DATA = Path(os.environ.get("ZFL_DATA", Path(__file__).resolve().parents[3] / "data"))
NORMAL_CSV, ATTACK_CSV = DATA / "WADI_14days_new.csv", DATA / "WADI_attackdataLABLE.csv"
STAGE_RE = re.compile(r"^(1|2|2A|2B|3)_")
SKIP_S, NORMAL_TRAIN, GRACE_S, MAX_GAP_S = 6 * 3600, 0.85, 900, 5
LABEL = "Attack LABLE (1:No Attack, -1:Attack)"


def zone_of(tag: str) -> str:
    return {"1": "W1", "2": "W2", "2A": "W2", "2B": "W2", "3": "W3"}[STAGE_RE.match(tag).group(1)]


def is_actuator(tag: str) -> bool:
    return tag.endswith("_STATUS") or "_LS_" in tag


def _read(path: Path, header: int, cols: list[str] | None):
    head = pd.read_csv(path, header=header, nrows=0)
    head.columns = head.columns.str.strip()
    names = list(head.columns)
    use = ["Row", "Date"] + (cols if cols is not None else [c for c in names if STAGE_RE.match(c)])
    if LABEL in names:
        use = use + [LABEL]
    pos = [names.index(c) for c in use]
    raw = [n for n in pd.read_csv(path, header=header, nrows=0).columns]   # unstripped names for dtype
    dt = {raw[i]: np.float32 for i, c in zip(pos, use) if STAGE_RE.match(c) or c == LABEL}
    parts = []
    for ch in pd.read_csv(path, header=header, usecols=pos, dtype=dt, chunksize=100_000):   # float32, low memory
        ch.columns = ch.columns.str.strip()
        parts.append(ch[["Row"] + [c for c in use if c != "Row"]])
    df = pd.concat(parts, ignore_index=True)
    return df


def load_frame() -> tuple[pd.DataFrame, list[str]]:
    nrm = _read(NORMAL_CSV, 0, None)
    tags = [c for c in nrm.columns if STAGE_RE.match(c) and "_FQ_" not in c]
    keep = [c for c in tags if nrm[c].notna().any() and nrm[c].min() != nrm[c].max()]
    nrm = nrm[["Row", "Date", *keep]]
    att = _read(ATTACK_CSV, 1, keep)
    parts = []
    for df, name in ((nrm, "normal"), (att, "attack")):
        d0 = pd.to_datetime(str(df["Date"].iloc[0]).strip(), format="%m/%d/%Y" if name == "normal" else "%m/%d/%y")
        row = pd.to_numeric(df["Row"]).to_numpy()
        f = df[keep].ffill().bfill()
        f["_t"] = d0 + pd.to_timedelta(row - row[0], unit="s")
        f["_file"] = name
        f["_is_att"] = (pd.to_numeric(df[LABEL]) == -1).to_numpy() if name == "attack" else False
        parts.append(f)
    nrm_f = parts[0][parts[0]["_t"] >= parts[0]["_t"].iloc[0] + pd.Timedelta(seconds=SKIP_S)]
    df = pd.concat([nrm_f, parts[1]], ignore_index=True)
    del nrm, att, parts

    # attacks = contiguous label segments of the attack file
    is_att = df["_is_att"].to_numpy(bool)
    seg = np.flatnonzero(np.diff(np.r_[0, is_att.astype(int), 0]))
    aid = np.full(len(df), -1)
    for i, (s, e) in enumerate(zip(seg[::2], seg[1::2])):
        aid[s:e] = i + 1
    df["_attack"] = aid
    df["_cls"] = np.where(aid == -1, NORMAL, "attack")
    split = np.empty(len(df), dtype=object)
    nn = np.flatnonzero((df["_file"] == "normal").to_numpy())
    a = int(len(nn) * NORMAL_TRAIN)
    split[nn[:a]], split[nn[a:]] = "train", "val"
    split[(df["_file"] == "attack").to_numpy()] = "test"
    t = df["_t"].to_numpy()
    for s, e in zip(seg[::2], seg[1::2]):
        g = (t > t[e - 1]) & (t <= t[e - 1] + np.timedelta64(GRACE_S, "s")) & ~is_att
        split[g & (split == "test")] = "grace"
    df["_split"] = split
    gap = np.r_[True, np.diff(t).astype("timedelta64[s]").astype(int) > MAX_GAP_S]
    df["_block"] = np.cumsum(gap | np.r_[True, df["_file"].to_numpy()[1:] != df["_file"].to_numpy()[:-1]])
    return df, keep


def attacks_of(df: pd.DataFrame) -> list[dict]:
    out = []
    for aid in sorted(set(df["_attack"]) - {-1}):
        t = df.loc[df["_attack"] == aid, "_t"]
        out.append({"id": int(aid), "start": t.iloc[0], "end": t.iloc[-1], "points": [], "technique": "attack"})
    return out


def build_dataset(cfg, df: pd.DataFrame, feats: list[str]) -> Dataset:
    """GRAD-RL Dataset with the window / scaler settings of `cfg` (the SWaT GRAD-RL config)."""
    X = df[feats].to_numpy(np.float32)
    df = df.drop(columns=feats)          # the frame keeps only the meta columns (memory)
    row_split = df["_split"].to_numpy()
    trn = (df["_cls"].to_numpy() == NORMAL) & (row_split == "train")
    spans = np.maximum(np.percentile(X[trn], 99.9, 0) - np.percentile(X[trn], 0.1, 0), 1.0)
    sc = cfg["scaler"]
    scaler = RobustScaler.fit(X[trn], spans, sc["floor_fraction_of_span"], sc["clip"])
    Xs = scaler.transform(X)
    T = int(cfg["window"]["length"])
    block = df["_block"].to_numpy()
    ends = np.arange(T - 1, len(df))
    ok = (block[ends - T + 1] == block[ends]) & (row_split[ends - T + 1] == row_split[ends])
    ends = ends[ok]
    return Dataset(cfg=cfg, frame=df, features=feats, X=X, Xs=Xs, scaler=scaler, end=ends,
                   split=row_split[ends].astype(str), cls=df["_cls"].to_numpy()[ends].astype(str),
                   episode=block[ends], attack=df["_attack"].to_numpy()[ends], classes=[NORMAL])
