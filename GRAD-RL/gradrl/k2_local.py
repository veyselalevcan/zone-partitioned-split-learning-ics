"""K2-local: stage-agnostic technique classifier.

The global K2 learns tag-specific patterns and does not transfer to attack points it has
not seen. K2-local first localises the incident (invariant asset, else K1 culprit asset)
and then describes it with features that mean the same thing at every stage:

  invariant evidence   number of control / physics violations, at the asset and plant-wide
  K1 attribution       share of the reconstruction error on actuators vs sensors,
                       whether the top culprit is an actuator, how many assets are involved
  state                actuators at the asset outside their normal mode, plant-wide count,
                       largest sensor deviation and slope at the asset
  strength             log(1 + K1 score / threshold)

Classes: the MITRE techniques of the training attacks (Normal is decided by K1/invariants).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import xgboost as xgb
from sklearn.utils.class_weight import compute_sample_weight

FEATURES = ["ctrl_viol_asset", "phys_viol_asset", "ctrl_viol_all", "phys_viol_all", "k1_actuator_share",
            "top1_is_actuator", "top3_actuators", "assets_involved", "log_k1_ratio", "asset_act_offmode",
            "plant_act_offmode", "asset_sensor_maxdev", "asset_sensor_maxslope"]


class K2Local:
    def __init__(self, features: list[str], feature_asset: dict[str, str], actuator_regex: str,
                 inv_meta: list[dict], cfg: dict):
        self.features = features
        self.asset_of = np.array([feature_asset.get(f, "?") for f in features])
        self.is_act = np.array([bool(re.match(actuator_regex, f)) for f in features])
        self.inv_asset = np.array([d["asset"] for d in inv_meta]) if inv_meta else np.array([])
        self.inv_ctrl = np.array([d["evidence"] == "control" for d in inv_meta], dtype=bool)
        self.cfg, self.actuator_regex = cfg, actuator_regex
        self.mode: np.ndarray | None = None
        self.classes: list[str] = []
        self.model: xgb.XGBClassifier | None = None

    def fit_modes(self, X_normal: np.ndarray) -> None:
        """Most frequent value of every actuator in normal training data."""
        self.mode = np.array([np.bincount(np.clip(X_normal[:, j], 0, 9).astype(int)).argmax() if a else np.nan
                              for j, a in enumerate(self.is_act)], dtype=float)

    def locate(self, contrib: np.ndarray, inv_flags: np.ndarray) -> np.ndarray:
        """Asset per window: violated invariant's asset (control first), else K1 top culprit's asset."""
        out = self.asset_of[contrib.argmax(1)].copy()
        if inv_flags.size:
            for i in np.flatnonzero(inv_flags.any(1)):
                f = inv_flags[i]
                j = np.flatnonzero(f & self.inv_ctrl)
                out[i] = self.inv_asset[(j if len(j) else np.flatnonzero(f))[0]]
        return out

    def featurize(self, contrib: np.ndarray, ratio: np.ndarray, inv_flags: np.ndarray,
                  x_last: np.ndarray, w_scaled: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        n = len(ratio)
        asset = self.locate(contrib, inv_flags)
        Fm = np.zeros((n, len(FEATURES)), dtype=np.float32)
        top3 = np.argsort(-contrib, axis=1)[:, :3]
        offmode = self.is_act[None, :] & (np.abs(x_last - np.nan_to_num(self.mode)[None, :]) > 0.5)
        slope = np.abs(w_scaled[:, -1, :] - w_scaled[:, 0, :])
        dev = np.abs(w_scaled[:, -1, :])
        for i in range(n):
            at = self.asset_of == asset[i]
            sens = at & ~self.is_act
            if inv_flags.size:
                ia = self.inv_asset == asset[i]
                Fm[i, 0] = (inv_flags[i] & self.inv_ctrl & ia).sum()
                Fm[i, 1] = (inv_flags[i] & ~self.inv_ctrl & ia).sum()
                Fm[i, 2] = (inv_flags[i] & self.inv_ctrl).sum()
                Fm[i, 3] = (inv_flags[i] & ~self.inv_ctrl).sum()
            Fm[i, 4] = contrib[i, self.is_act].sum()
            Fm[i, 5] = float(self.is_act[top3[i, 0]])
            Fm[i, 6] = self.is_act[top3[i]].sum()
            shares = {}
            for a, c in zip(self.asset_of, contrib[i]):
                shares[a] = shares.get(a, 0.0) + c
            Fm[i, 7] = sum(v > 0.15 for v in shares.values())
            Fm[i, 8] = np.log1p(max(ratio[i], 0.0))
            Fm[i, 9] = offmode[i, at].mean() if (at & self.is_act).any() else 0.0
            Fm[i, 10] = offmode[i].sum()
            Fm[i, 11] = dev[i, sens].max() if sens.any() else 0.0
            Fm[i, 12] = slope[i, sens].max() if sens.any() else 0.0
        return Fm, asset

    def fit(self, Xf: np.ndarray, y: np.ndarray) -> "K2Local":
        self.classes = sorted(set(y))
        yi = np.array([self.classes.index(v) for v in y])
        self.model = xgb.XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.9,
                                       colsample_bytree=0.9, objective="multi:softprob",
                                       num_class=len(self.classes), random_state=self.cfg.get("seed", 42), n_jobs=4)
        self.model.fit(Xf, yi, sample_weight=compute_sample_weight("balanced", yi))
        return self

    def predict_proba(self, Xf: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(Xf)

    def explain(self, x: np.ndarray, cls: str, top: int = 4) -> list[tuple[str, float]]:
        c = self.model.get_booster().predict(xgb.DMatrix(x.reshape(1, -1)), pred_contribs=True)
        v = c[0, self.classes.index(cls), :-1]
        return [(FEATURES[i], float(v[i])) for i in np.argsort(-np.abs(v))[:top]]

    def save(self, d: Path) -> None:
        self.model.save_model(d / "k2_local_xgb.json")
        (d / "k2_local_meta.json").write_text(json.dumps({"classes": self.classes, "mode": self.mode.tolist(),
                                                          "actuator_regex": self.actuator_regex}, indent=2))

    def load(self, d: Path) -> "K2Local":
        m = json.loads((d / "k2_local_meta.json").read_text())
        self.classes, self.mode = m["classes"], np.array(m["mode"], dtype=float)
        self.model = xgb.XGBClassifier()
        self.model.load_model(d / "k2_local_xgb.json")
        return self
