"""Configuration loading. All paths in YAML files are relative to the project root."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    raw: dict[str, Any]
    path: Path

    def __getitem__(self, key: str) -> Any:
        return self.raw[key]

    def resolve(self, rel: str) -> Path:
        return (PROJECT_ROOT / rel).resolve()

    @property
    def name(self) -> str:
        return self.raw["dataset"]["name"]

    @property
    def artifacts_dir(self) -> Path:
        d = PROJECT_ROOT / "artifacts" / self.name
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def results_dir(self) -> Path:
        d = PROJECT_ROOT / "results" / self.name
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def feature_names(self) -> list[str]:
        return list(self.raw["dataset"]["features"].keys())

    @property
    def feature_spans(self) -> list[float]:
        return [float(v["span"]) for v in self.raw["dataset"]["features"].values()]


def load_config(name_or_path: str = "grfics") -> Config:
    p = Path(name_or_path)
    if not p.suffix:
        p = PROJECT_ROOT / "configs" / f"{name_or_path}.yaml"
    with open(p, encoding="utf-8") as f:
        return Config(raw=yaml.safe_load(f), path=p)


def load_yaml(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)
