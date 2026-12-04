"""Extra SWaT sites for the horizontal level (DESIGN.md D11, section 6): A10 (Dec 2023), A11 (Feb 2026).

Columns are renamed to the 2015 tags with the tag map of DATA_INVENTORY E3 ('Bad Input' -> NaN,
forward-filled). A10 has minute stamps only: 1 s stamps = minute + row index within the minute
(inventory E). Start-up is skipped: first 6 h of A10 (2015 rule), first 1 h of each A11 day.
Rows are cut chronologically into train / val / test (70 / 15 / 15 %); `block` changes at day
boundaries, gaps > 5 s and split boundaries, so windows never straddle them.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

# Later SWaT campaigns: env ZFL_ITRUST, else <ZFL_DATA>/itrust, default ../data/itrust next to the repository.
ITRUST = Path(os.environ.get("ZFL_ITRUST",
                             Path(os.environ.get("ZFL_DATA", Path(__file__).resolve().parents[3] / "data")) / "itrust"))
SKIP_S = {"A10": 6 * 3600, "A11": 3600}


@dataclass
class Site:
    name: str
    X: np.ndarray            # raw rows, 2015 feature order
    t: np.ndarray
    split: np.ndarray        # per row: train / val / test
    block: np.ndarray

    def ends(self, T: int, split: str | None = None) -> np.ndarray:
        e = np.arange(T - 1, len(self.X))
        e = e[self.block[e] == self.block[e - T + 1]]
        return e if split is None else e[self.split[e] == split]


def _read(name: str, cols: list[str]) -> list[pd.DataFrame]:
    if name == "A10":
        df = pd.read_csv(ITRUST / "SWaT_A10_Dec2023" / "SWaT.A10_Dec 2023 Historian Data.csv", usecols=["t_stamp", *cols],
                         low_memory=False)
        t = pd.to_datetime(df["t_stamp"], format="%d/%m/%Y %H:%M")
        df["_t"] = t + pd.to_timedelta(df.groupby(t).cumcount(), unit="s")
        return [df]
    out = []
    for f in sorted((ITRUST / "SWaT_A11_Feb2026").glob("*.csv")):
        df = pd.read_csv(f, usecols=["t_stamp", *cols], low_memory=False)
        df["_t"] = pd.to_datetime(df["t_stamp"])
        out.append(df)
    return out


def load_site(name: str, features: list[str], split=(0.70, 0.15)) -> Site:
    tmap = pd.read_csv(ITRUST / "swat_tag_map_2015_2019plus.csv").set_index("tag2015")["tag2019plus"]
    parts = []
    for day, df in enumerate(_read(name, [tmap[f] for f in features])):
        df = df[df["_t"] >= df["_t"].iloc[0] + pd.Timedelta(seconds=SKIP_S[name])]
        x = df[[tmap[f] for f in features]].apply(pd.to_numeric, errors="coerce").ffill().bfill()
        parts.append((x.to_numpy(np.float64), df["_t"].to_numpy(), day))
    X = np.concatenate([p[0] for p in parts])
    t = np.concatenate([p[1] for p in parts])
    day = np.concatenate([np.full(len(p[0]), p[2]) for p in parts])
    n = len(X)
    a, b = int(n * split[0]), int(n * sum(split))
    sp = np.array(["train"] * a + ["val"] * (b - a) + ["test"] * (n - b), dtype=object)
    gap = np.r_[True, np.diff(t).astype("timedelta64[s]").astype(int) > 5]
    block = np.cumsum(gap | np.r_[True, day[1:] != day[:-1]] | np.r_[True, sp[1:] != sp[:-1]])
    return Site(name, X, t, sp, block)
