"""Attack campaigns A12 (Mar 2026) and CISS 2019 in the 2015 tag set (DESIGN.md section 6, Phase 6b).

See scripts/13_extra_labels.py for the window and normal rules. Rows are 1 s; `day` separates the
CISS days (and is the block for windows).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from zfl.sites import ITRUST

STARTUP_S = 3600          # first hour of every day skipped for normal data (A11 rule)
GUARD_S = 1800            # normal rows keep >= 30 min distance from every listed entry or window
CISS_DEFAULT_S = 300      # CISS window length without a matching AR entry
TAG_RE = re.compile(r"\b(LIT|FIT|AIT|PIT|DPIT|MV|UV|P)-?\s?(\d{3})\b", re.I)
PUMP_RE = re.compile(r"\bpump\s+(\d{3})\b", re.I)


@dataclass
class Campaign:
    name: str
    X: np.ndarray
    t: np.ndarray
    day: np.ndarray
    attacks: list[dict]
    marks: list[tuple] = field(default_factory=list)   # (start, end) of every listed entry or window


def _frame(df: pd.DataFrame, tags: list[str], tmap) -> np.ndarray:
    return df[[tmap[f] for f in tags]].apply(pd.to_numeric, errors="coerce").ffill().bfill().to_numpy(np.float64)


def _excel(x) -> pd.Timestamp:
    return pd.Timestamp("1899-12-30") + pd.to_timedelta(float(x), unit="D")


def ciss_entries() -> pd.DataFrame:
    d = pd.read_csv(ITRUST / "CISS2019_A1" / "CISS2019_list_of_attacks.csv")
    d = d[d["Launch"].notna()].copy()
    d["time"] = d["Launch"].map(_excel).dt.round("s")
    tags = []
    for s in d["Description"].fillna(""):
        tg = {f"{a.upper()}{b}" for a, b in TAG_RE.findall(s)} | {f"P{b}" for b in PUMP_RE.findall(s)}
        tags.append(sorted(tg))
    d["tags"] = tags
    return d


def load_campaign(name: str, tags: list[str]) -> Campaign:
    tmap = pd.read_csv(ITRUST / "swat_tag_map_2015_2019plus.csv").set_index("tag2015")["tag2019plus"]
    if name == "A12":
        df = pd.read_csv(ITRUST / "SWaT_A12_Mar2026" / "11-Mar-2026_0900_1700.csv",
                         usecols=["t_stamp", *[tmap[f] for f in tags]], low_memory=False)
        t = pd.to_datetime(df["t_stamp"], format="%d-%b-%Y %H:%M:%S").to_numpy()
        lst = pd.read_csv(ITRUST / "SWaT_A12_Mar2026" / "A12_list_of_attacks.csv")
        att = [{"id": int(r.id), "start": pd.Timestamp(r.start_local), "end": pd.Timestamp(r.end_local),
                "targets": r.targets.split(";"), "description": r.name} for r in lst.itertuples()]
        return Campaign(name, _frame(df, tags, tmap), t, np.zeros(len(df), int), att,
                        [(a["start"], a["end"]) for a in att])
    Xs, ts, days = [], [], []
    for k, day in enumerate((27, 28, 29, 30)):
        df = pd.read_csv(ITRUST / "CISS2019_A1" / f"{day} August.csv",
                         usecols=["t_stamp", *[tmap[f] for f in tags]], low_memory=False)
        ts.append(pd.to_datetime(df["t_stamp"], dayfirst=True, format="mixed").to_numpy())
        Xs.append(_frame(df, tags, tmap))
        days.append(np.full(len(df), k))
    e = ciss_entries()
    wins = []
    for r in e[(e["Attack Info"] == "AL") & (pd.to_numeric(e["Success"], errors="coerce") == 1) & (e["tags"].map(len) > 0)].itertuples():
        ar = e[(e["Attack Info"] == "AR") & (e["Attack ID"] == r._3) & (e["Description"] == r.Description)
               & (e["time"] > r.time)]
        end = ar["time"].min() if len(ar) else r.time + pd.Timedelta(seconds=CISS_DEFAULT_S)
        wins.append([r.time, end, set(r.tags), [f"{r._3}: {r.Description}"]])
    wins.sort(key=lambda w: w[0])
    merged = []
    for w in wins:
        if merged and w[0] <= merged[-1][1] and w[0].date() == merged[-1][0].date():
            m = merged[-1]
            m[1], m[2], m[3] = max(m[1], w[1]), m[2] | w[2], m[3] + w[3]
        else:
            merged.append(w)
    att = [{"id": i + 1, "start": s, "end": en, "targets": sorted(tg), "description": " | ".join(ds)}
           for i, (s, en, tg, ds) in enumerate(merged)]
    marks = [(s, s) for s in e["time"]] + [(a["start"], a["end"]) for a in att]
    return Campaign(name, np.concatenate(Xs), np.concatenate(ts), np.concatenate(days), att, marks)


def normal_mask(c: Campaign) -> np.ndarray:
    t = c.t
    ok = np.ones(len(t), bool)
    for d in np.unique(c.day):
        sel = c.day == d
        ok[sel] &= t[sel] >= t[sel][0] + np.timedelta64(STARTUP_S, "s")
    g = np.timedelta64(GUARD_S, "s")
    for s, e in c.marks:
        ok &= ~((t >= np.datetime64(s) - g) & (t <= np.datetime64(e) + g))
    return ok
