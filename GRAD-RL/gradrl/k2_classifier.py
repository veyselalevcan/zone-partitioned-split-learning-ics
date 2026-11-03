"""K2 - XGBoost technique classifier over window summary features.

Classes = Normal + MITRE techniques that have training data. Including Normal lets K2
disagree with K1: K1 alarm + K2 "Normal" -> UNKNOWN technique (possible new variant).
Early stopping uses the validation split; the test split is never seen in training.
Explanations: exact TreeSHAP contributions from XGBoost (pred_contribs=True).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import xgboost as xgb
from sklearn.utils.class_weight import compute_sample_weight

from .data import window_feature_names, window_features


class K2Classifier:
    def __init__(self, classes: list[str], features: list[str], cfg: dict, feature_idx: list[int] | None = None):
        self.classes = list(classes)
        self.features = list(features)
        self.idx = list(feature_idx if feature_idx is not None else range(len(features)))
        self.feature_names = window_feature_names([features[i] for i in self.idx])
        self.cfg = cfg
        self.model: xgb.XGBClassifier | None = None

    def featurize(self, w: np.ndarray) -> np.ndarray:
        """Scaled windows (n, T, F) -> K2 input over the selected features."""
        return window_features(w[..., self.idx])

    def fit(self, Xtr: np.ndarray, ytr: np.ndarray, Xva: np.ndarray, yva: np.ndarray) -> "K2Classifier":
        c = self.cfg
        ytr_i = np.array([self.classes.index(y) for y in ytr])
        yva_i = np.array([self.classes.index(y) for y in yva])
        self.model = xgb.XGBClassifier(
            n_estimators=c["n_estimators"], max_depth=c["max_depth"], learning_rate=c["learning_rate"],
            subsample=c["subsample"], colsample_bytree=c["colsample_bytree"],
            objective="multi:softprob", num_class=len(self.classes), eval_metric="mlogloss",
            early_stopping_rounds=c["early_stopping_rounds"], random_state=c["seed"], n_jobs=4,
        )
        self.model.fit(Xtr, ytr_i, sample_weight=compute_sample_weight("balanced", ytr_i),
                       eval_set=[(Xva, yva_i)], verbose=False)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(X)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.asarray(self.classes)[self.predict_proba(X).argmax(1)]

    def explain(self, x: np.ndarray, cls: str, top: int = 5) -> list[tuple[str, float]]:
        """Top TreeSHAP contributions of one sample towards class `cls`."""
        contrib = self.model.get_booster().predict(xgb.DMatrix(x.reshape(1, -1)), pred_contribs=True)
        k = self.classes.index(cls)
        v = contrib[0, k, :-1]          # last column is the bias term
        order = np.argsort(-np.abs(v))[:top]
        return [(self.feature_names[i], float(v[i])) for i in order]

    def save(self, d: Path) -> None:
        d.mkdir(parents=True, exist_ok=True)
        self.model.save_model(d / "k2_xgb.json")
        (d / "k2_meta.json").write_text(json.dumps(
            {"classes": self.classes, "features": self.features, "feature_idx": self.idx, "cfg": self.cfg,
             "best_iteration": int(self.model.best_iteration)}, indent=2))

    @classmethod
    def load(cls, d: Path) -> "K2Classifier":
        meta = json.loads((d / "k2_meta.json").read_text())
        k2 = cls(meta["classes"], meta["features"], meta["cfg"], meta["feature_idx"])
        k2.model = xgb.XGBClassifier()
        k2.model.load_model(d / "k2_xgb.json")
        return k2
