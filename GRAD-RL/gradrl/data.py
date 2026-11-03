"""Dataset adapters, chronological/attack-wise splits, scaling and windows.

Design rules:
  * The scaler is fitted on normal TRAIN rows only; every feature has a scale floor
    derived from its span, so a feature that is constant in normal operation cannot
    dominate the reconstruction error (the SWaT AIT401 failure of v1).
  * Windows never straddle a label change, a time gap or a split boundary.
  * SWaT: attacks are split attack-wise (stratified by technique), so K2 is tested on
    attacks it has never seen. K1 never sees attacks at all.

Every adapter returns a frame with: _t, features, _label, _cls, _attack, _split, _block.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import joblib
import numpy as np
import pandas as pd

from .config import Config, load_yaml

NORMAL = "Normal"


@dataclass
class RobustScaler:
    center: np.ndarray
    scale: np.ndarray
    clip: float

    @classmethod
    def fit(cls, x: np.ndarray, spans: np.ndarray, floor_frac: float, clip: float) -> "RobustScaler":
        return cls(center=np.median(x, axis=0), scale=np.maximum(x.std(axis=0), floor_frac * spans), clip=clip)

    def transform(self, x: np.ndarray) -> np.ndarray:
        return np.clip((x - self.center) / self.scale, -self.clip, self.clip).astype(np.float32)


@dataclass
class Dataset:
    cfg: Config
    frame: pd.DataFrame
    features: list[str]
    X: np.ndarray                  # raw features (rows, F)
    Xs: np.ndarray                 # scaled features (rows, F)
    scaler: RobustScaler
    end: np.ndarray                # window end rows
    split: np.ndarray
    cls: np.ndarray
    episode: np.ndarray            # block id
    attack: np.ndarray             # attack id (-1 for normal)
    classes: list[str] = field(default_factory=list)

    @property
    def T(self) -> int:
        return int(self.cfg["window"]["length"])

    def windows(self, idx: np.ndarray | None = None, scaled: bool = True) -> np.ndarray:
        src = self.Xs if scaled else self.X
        ends = self.end if idx is None else self.end[idx]
        return src[ends[:, None] + np.arange(-self.T + 1, 1)[None, :]]

    def chunks(self, idx: np.ndarray, size: int = 20000):
        for i in range(0, len(idx), size):
            yield idx[i:i + size], self.windows(idx[i:i + size])

    def mask(self, split: str | None = None, cls: str | None = None, normal: bool | None = None) -> np.ndarray:
        m = np.ones(len(self.end), dtype=bool)
        if split is not None:
            m &= self.split == split
        if cls is not None:
            m &= self.cls == cls
        if normal is not None:
            m &= (self.cls == NORMAL) == normal
        return m


def window_features(w: np.ndarray) -> np.ndarray:
    """Summary features of scaled windows (n, T, F) -> (n, 6F) for K2."""
    return np.concatenate([w[:, -1, :], w.mean(1), w.std(1), w.min(1), w.max(1), w[:, -1, :] - w[:, 0, :]],
                          axis=1).astype(np.float32)


def window_feature_names(features: list[str]) -> list[str]:
    return [f"{s}({f})" for s in ("last", "mean", "std", "min", "max", "slope") for f in features]


def _blocks(frame: pd.DataFrame, max_gap_s: float) -> np.ndarray:
    gap = frame["_t"].diff().dt.total_seconds().fillna(0).to_numpy() > max_gap_s
    change = (frame["_label"] != frame["_label"].shift()).to_numpy()
    return np.cumsum(gap | change)


# --------------------------------------------------------------------------- GRFICS
def _load_grfics(cfg: Config) -> tuple[pd.DataFrame, list[str]]:
    d, s = cfg["dataset"], cfg["split"]
    feats = list(d["features"].keys())
    df = pd.read_csv(cfg.resolve(d["csv"]), low_memory=False)
    df.columns = df.columns.str.strip()
    df["_t"] = pd.to_datetime(df[d["timestamp_col"]], format="mixed", utc=True)
    df["_label"] = df[d["label_col"]].astype(str).str.strip()
    l2t = d["label_to_technique"]
    df["_cls"] = df["_label"].map(lambda l: NORMAL if l == d["normal_label"] else l2t.get(l, "UNKNOWN"))
    df = df.dropna(subset=feats).reset_index(drop=True)
    df["_block"] = _blocks(df, float(d["max_gap_s"]))
    df["_attack"] = np.where(df["_cls"] == NORMAL, -1, df["_block"])

    split = np.empty(len(df), dtype=object)
    nidx = np.flatnonzero(df["_cls"].to_numpy() == NORMAL)
    a, b = int(len(nidx) * s["normal_train"]), int(len(nidx) * (s["normal_train"] + s["normal_val"]))
    split[nidx[:a]], split[nidx[a:b]], split[nidx[b:]] = "train", "val", "test"
    T = int(cfg["window"]["length"])
    for _, g in df[df["_cls"] != NORMAL].groupby("_block"):
        idx = g.index.to_numpy()
        m = len(idx)
        if m - T + 1 < s["min_class_windows"]:
            split[idx] = "test"
            continue
        a, b = int(m * s["episode_train"]), int(m * (s["episode_train"] + s["episode_val"]))
        split[idx[:a]], split[idx[a:b]], split[idx[b:]] = "train", "val", "test"
    df["_split"] = split
    return df, feats


# --------------------------------------------------------------------------- SWaT
def load_swat_attacks(cfg: Config) -> list[dict]:
    return [a for a in load_yaml(cfg.resolve(cfg["dataset"]["attacks"]))["attacks"] if a["technique"]]


def _read_swat(path, fmt: str) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    df.columns = df.columns.str.strip()
    df["_t"] = pd.to_datetime(df["Timestamp"].astype(str).str.strip(), format=fmt)
    df["_raw_label"] = df["Normal/Attack"].astype(str).str.replace(" ", "").str.strip()
    return df


def _load_swat(cfg: Config) -> tuple[pd.DataFrame, list[str]]:
    d, s = cfg["dataset"], cfg["split"]
    fmt = d["timestamp_format"]
    normal = _read_swat(cfg.resolve(d["normal_csv"]), fmt).iloc[int(d["skip_initial_rows"]):]
    attack = _read_swat(cfg.resolve(d["attack_csv"]), fmt)
    feats = [c for c in normal.columns if c not in ("Timestamp", "Normal/Attack", "_t", "_raw_label")]
    df = pd.concat([normal.assign(_file="normal"), attack.assign(_file="attack")], ignore_index=True)

    # attack id / technique from the official list (time containment)
    attacks = load_swat_attacks(cfg)
    aid = np.full(len(df), -1)
    is_att = (df["_raw_label"] == "Attack").to_numpy()
    t = df["_t"].to_numpy()
    for a in attacks:
        m = is_att & (t >= np.datetime64(a["start"])) & (t <= np.datetime64(a["end"]))
        aid[m] = a["id"]
    tech = {a["id"]: a["technique"] for a in attacks}
    df["_attack"] = aid
    df["_cls"] = [NORMAL if x == -1 else tech[x] for x in aid]
    df.loc[is_att & (aid == -1), "_cls"] = "UNMATCHED"
    df["_label"] = np.where(aid == -1, np.where(is_att, "Attack(unmatched)", NORMAL), "A" + pd.Series(aid).astype(str))

    # splits
    split = np.empty(len(df), dtype=object)
    nn = np.flatnonzero((df["_file"] == "normal").to_numpy())
    a = int(len(nn) * s["normal_train"])
    split[nn[:a]], split[nn[a:]] = "train", "val"
    att_normal = (df["_file"] == "attack").to_numpy() & ~is_att
    split[att_normal] = "test"
    # grace period after each attack: recovery rows are labelled Normal by iTrust
    grace = np.zeros(len(df), dtype=bool)
    for a_ in attacks:
        e = np.datetime64(a_["end"])
        grace |= att_normal & (t > e) & (t <= e + np.timedelta64(int(s["post_attack_grace_s"]), "s"))
    split[grace] = "grace"
    by_tech: dict[str, list[dict]] = {}
    for a_ in sorted(attacks, key=lambda x: x["start"]):
        by_tech.setdefault(a_["technique"], []).append(a_)
    assign: dict[int, str] = {}
    pattern = s["attack_pattern"]
    for lst in by_tech.values():
        for i, a_ in enumerate(lst):
            assign[a_["id"]] = pattern[i % len(pattern)]
        if "test" not in [assign[x["id"]] for x in lst]:
            assign[lst[-1]["id"]] = "test"
    for x, sp in assign.items():
        split[aid == x] = sp
    split[df["_cls"].to_numpy() == "UNMATCHED"] = "excluded"
    rc = s.get("recalibration")
    if rc:
        m = att_normal & (t >= np.datetime64(rc["start"])) & (t <= np.datetime64(rc["end"]))
        split[m & (split == "test")] = "recal"
    df["_split"] = split
    df["_block"] = _blocks(df, float(d["max_gap_s"]))
    return df, feats


ADAPTERS = {"grfics": _load_grfics, "swat": _load_swat}


def load_frame(cfg: Config) -> tuple[pd.DataFrame, list[str]]:
    return ADAPTERS[cfg["dataset"]["type"]](cfg)


def feature_spans(cfg: Config, df: pd.DataFrame, feats: list[str]) -> np.ndarray:
    spec = cfg["dataset"].get("features")
    if isinstance(spec, dict):
        return np.array([float(spec[f]["span"]) for f in feats])
    x = df.loc[df["_split"] == "train", feats].to_numpy(dtype=np.float64)
    return np.maximum(np.percentile(x, 99.9, axis=0) - np.percentile(x, 0.1, axis=0), 1.0)


def build_dataset(cfg: Config, scaler: RobustScaler | None = None) -> Dataset:
    df, feats = load_frame(cfg)
    X = df[feats].to_numpy(dtype=np.float64)
    row_split = df["_split"].to_numpy()
    if scaler is None:
        sc = cfg["scaler"]
        train_normal = (df["_cls"].to_numpy() == NORMAL) & (row_split == "train")
        scaler = RobustScaler.fit(X[train_normal], feature_spans(cfg, df, feats), sc["floor_fraction_of_span"], sc["clip"])
    Xs = scaler.transform(X)

    T = int(cfg["window"]["length"])
    block = df["_block"].to_numpy()
    ends = np.arange(T - 1, len(df))
    start = ends - T + 1
    ok = (block[start] == block[ends]) & (row_split[start] == row_split[ends])
    ends = ends[ok]
    cls = df["_cls"].to_numpy()[ends].astype(str)
    win_split = row_split[ends].astype(str)
    classes = [NORMAL] + sorted(str(c) for c in set(cls[win_split == "train"]) if c not in (NORMAL, "UNMATCHED"))
    return Dataset(cfg=cfg, frame=df, features=feats, X=X, Xs=Xs, scaler=scaler, end=ends, split=win_split,
                   cls=cls, episode=block[ends], attack=df["_attack"].to_numpy()[ends], classes=classes)


def save_scaler(scaler: RobustScaler, path) -> None:
    joblib.dump(scaler, path)


def load_scaler(path) -> RobustScaler:
    return joblib.load(path)
