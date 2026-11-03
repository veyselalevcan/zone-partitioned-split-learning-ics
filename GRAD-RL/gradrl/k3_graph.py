"""K3 - Attack graph over the plant topology (networkx) and CVSS 4.0-based risk scoring.

Per-asset impact (GRAD-RL Eq. 4-6, with two corrections):

  I_w(v)  = 1 - (1-C)(1-I)(1-A)(1 - min(1, w_s * S))          (= I_base^w / 6.42, Eq. 5)
            S is the CVSS 4.0 Safety (human impact) metric, overweighted by w_s = 1.5.
            Correction 1: min(1, w_s*S) keeps the factor in [0, 1] for S > 0.67.
  u(v)    = min(1, P(v) * criticality(v) * I_w(v) * (1 + C_B(v)))   (Eq. 6 on the graph)
            P(v)   : most-probable propagation probability from the attacked asset(s)
            C_B(v) : normalised betweenness centrality (networkx, Brandes)

Technique consequence:

  E_c     = u_max + gamma * (1 - u_max) * (1 - prod_{v != argmax} (1 - u(v)))
  L_c     = prod over the weaknesses the impact steps keep exploiting of exploitability
            (residual exploitability once a weakness is mitigated)
  R_c     = 10 * E_c * (0.5 + 0.5 * L_c)

Runtime risk with K1/K2 evidence (Eq. 7, correction 2: bounded alpha):

  alpha   = max(0, score/tau - 1)
  a_bar   = min(1, ln(1 + alpha) / ln(1 + alpha_sat))
  R       = (1 + a_bar)/2 * sum_c p(c) * R_c
            K2 probabilities fold Normal into UNKNOWN when K1 alarms, so an anomaly K2
            cannot classify never gets zero risk.

Procedures may be parametric: "$target" is the asset that owns the K1 culprit sensor and
"$target_plc" its controller, so the TTP chain is walked from where the attack is seen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import networkx as nx
import numpy as np

from .config import load_yaml

DIMS = ("C", "I", "A", "S")
NORMAL, UNKNOWN = "Normal", "UNKNOWN"


@dataclass
class StepStatus:
    technique: str
    name: str
    tactic: str
    src: str
    dst: str
    weaknesses: list[dict]


@dataclass
class AssetImpact:
    asset: str
    dims: dict[str, float]
    probability: float
    path: list[str]
    i_w: float                      # CVSS-style weighted impact I_w(v)
    betweenness: float
    impact: float                   # u(v)
    damped_by: list[str] = field(default_factory=list)


@dataclass
class TechniqueAssessment:
    technique: str
    name: str
    tactic: str
    summary: str
    consequence: str
    target: str | None
    steps: list[StepStatus]
    impacts: list[AssetImpact]
    exposure: float
    sustainment: float
    consequence_risk: float


@dataclass
class RiskResult:
    risk: float
    technique: str
    probs: dict[str, float]
    evidence_factor: float
    alpha: float
    contributions: dict[str, float]
    assessment: TechniqueAssessment | None


class Topology:
    def __init__(self, path: Path):
        spec = load_yaml(path)
        self.assets: dict[str, dict] = spec["assets"]
        self.g = nx.DiGraph()
        for a, d in self.assets.items():
            self.g.add_node(a, **{k: v for k, v in d.items() if k not in ("weaknesses", "safeguards")})
        for e in spec["edges"]:
            self.g.add_edge(e["src"], e["dst"], **e)
        self.betweenness = nx.betweenness_centrality(self.g, normalized=True)
        self.feature_asset = {f: a for a, d in self.assets.items() for f in d.get("features", [])}

    def name(self, asset: str) -> str:
        return self.assets.get(asset, {}).get("name", asset)

    def weakness(self, asset: str, cwe: str) -> dict | None:
        for w in self.assets.get(asset, {}).get("weaknesses", []) or []:
            if w["cwe"] == cwe:
                return w
        return None

    def set_mitigated(self, asset: str, cwe: str, mitigated: bool = True) -> None:
        w = self.weakness(asset, cwe)
        if w is None:
            raise KeyError(f"{asset} has no weakness {cwe}")
        w["mitigated"] = mitigated

    def set_safeguard(self, asset: str, sid: str, present: bool = True) -> None:
        for s in self.assets[asset].get("safeguards", []) or []:
            if s["id"] == sid:
                s["present"] = present
                return
        raise KeyError(f"{asset} has no safeguard {sid}")

    def most_probable_paths(self, src: str) -> dict[str, tuple[float, list[str]]]:
        dist, paths = nx.single_source_dijkstra(self.g, src, weight=lambda u, v, d: -math.log(d["p"]))
        return {v: (math.exp(-dist[v]), paths[v]) for v in dist}

    def carried(self, path: list[str]) -> set[str]:
        dims = set(DIMS)
        for u, v in zip(path, path[1:]):
            dims &= set(self.g.edges[u, v]["carries"])
        return dims


class RiskEngine:
    def __init__(self, knowledge_dir: Path, cfg: dict):
        self.cfg = cfg
        self.topology = Topology(knowledge_dir / "topology.yaml")
        self.procedures: dict[str, dict] = load_yaml(knowledge_dir / "procedures.yaml")["techniques"]
        self._cache: dict[tuple, TechniqueAssessment] = {}

    def invalidate(self) -> None:
        self._cache.clear()

    # ------------------------------------------------------------ procedures
    def _resolve(self, name: str, target: str | None) -> str | None:
        if not isinstance(name, str) or not name.startswith("$"):
            return name
        if target is None:
            return None
        if name == "$target":
            return target
        if name == "$target_plc":
            return self.topology.assets[target].get("plc", target)
        raise ValueError(f"unknown placeholder {name}")

    def _procedure(self, tech: str) -> dict:
        p = self.procedures.get(tech) or self.procedures[UNKNOWN]
        if "combine" not in p:
            return p
        parts = [self.procedures[t] for t in p["combine"]]
        steps, seen = [], set()
        for part in parts:
            for s in part["steps"]:
                key = (s["technique"], s["src"], s["dst"])
                if key not in seen:
                    seen.add(key)
                    steps.append(s)
        impacts: dict[str, dict[str, float]] = {}
        for part in parts:
            for a, dims in part["impacts"].items():
                cur = impacts.setdefault(a, {})
                for d, x in dims.items():
                    cur[d] = max(cur.get(d, 0.0), x)
        return {**p, "steps": steps, "impacts": impacts}

    def weighted_impact(self, dims: dict[str, float]) -> float:
        """I_w = 1 - (1-C)(1-I)(1-A)(1-min(1, w_s*S))."""
        prod = 1.0
        for d, x in dims.items():
            prod *= 1.0 - (min(1.0, self.cfg["safety_weight"] * x) if d == "S" else x)
        return 1.0 - prod

    def _u(self, asset: str, dims: dict[str, float]) -> tuple[float, float]:
        iw = self.weighted_impact(dims)
        crit = self.topology.assets[asset]["criticality"]
        return iw, min(1.0, crit * iw * (1.0 + self.topology.betweenness.get(asset, 0.0)))

    def _damp(self, asset: str, dims: dict[str, float]) -> tuple[dict[str, float], list[str]]:
        out, used = dict(dims), []
        for s in self.topology.assets[asset].get("safeguards", []) or []:
            if s.get("present"):
                for d in s["protects"]:
                    if d in out:
                        out[d] *= 1.0 - s["effectiveness"]
                        used.append(s["name"])
        return out, used

    # ------------------------------------------------------------ assessment
    def assess(self, tech: str, target: str | None = None) -> TechniqueAssessment:
        key = (tech, target)
        if key in self._cache:
            return self._cache[key]
        p = self._procedure(tech)
        topo, residual = self.topology, self.cfg["residual_exploitability"]
        excluded = set(self.cfg["sustain_exclude_tactics"])

        steps, L, used = [], 1.0, set()
        for s in p.get("steps", []):
            sustains = s["tactic"] not in excluded
            ws = []
            for asset, cwe in s.get("requires", []):
                asset = self._resolve(asset, target)
                if asset is None:
                    continue
                w = topo.weakness(asset, cwe)
                if w is None:
                    status, ex = "absent", residual
                elif w.get("mitigated"):
                    status, ex = "mitigated", residual
                else:
                    status, ex = "open", float(w["exploitability"])
                ws.append({"asset": asset, "cwe": cwe, "name": (w or {}).get("name", ""), "status": status,
                           "exploitability": ex, "sustains": sustains})
                if sustains and (asset, cwe) not in used:
                    used.add((asset, cwe))
                    L *= ex
            steps.append(StepStatus(s["technique"], s["name"], s["tactic"],
                                    self._resolve(s["src"], target) or s["src"],
                                    self._resolve(s["dst"], target) or s["dst"], ws))
        if not p.get("steps"):
            L = float(self.cfg["unknown_sustainment"])
        elif "combine" in p:
            L = max(self.assess(t, target).sustainment for t in p["combine"])

        direct: dict[str, dict[str, float]] = {}
        for a, dims in (p.get("impacts") or {}).items():
            a = self._resolve(a, target)
            if a is not None:
                cur = direct.setdefault(a, {})
                for d, x in dims.items():
                    cur[d] = max(cur.get(d, 0.0), x)
        if not direct and "generic_impact" in p and target:
            direct = {target: dict(p["generic_impact"])}

        best: dict[str, AssetImpact] = {}
        for a, dims in direct.items():
            d2, damp = self._damp(a, dims)
            iw, u = self._u(a, d2)
            best[a] = AssetImpact(a, d2, 1.0, [a], iw, topo.betweenness.get(a, 0.0), u, damp)
        for src, dims in direct.items():
            for v, (prob, path) in topo.most_probable_paths(src).items():
                if v in direct:
                    continue
                carried = topo.carried(path)
                d = {k: prob * x for k, x in dims.items() if k in carried}
                if not d:
                    continue
                d2, damp = self._damp(v, d)
                iw, u = self._u(v, d2)
                if v not in best or u > best[v].impact:
                    best[v] = AssetImpact(v, d2, prob, path, iw, topo.betweenness.get(v, 0.0), u, damp)
        impacts = sorted((ai for ai in best.values() if ai.impact > 1e-6), key=lambda x: -x.impact)

        if impacts:
            u = np.array([ai.impact for ai in impacts])
            rest = 1.0 - np.prod(1.0 - u[1:]) if len(u) > 1 else 0.0
            E = float(u[0] + self.cfg["cascade_gamma"] * (1.0 - u[0]) * rest)
        else:
            E = 0.0
        Rc = 10.0 * E * (0.5 + 0.5 * L)
        consequence = p.get("consequence", "")
        hazard_txt = topo.assets.get(target, {}).get("hazard") if target else None
        consequence = consequence.replace("{target_hazard}", hazard_txt or "possible physical process deviation")
        res = TechniqueAssessment(tech, p.get("name", tech), p.get("tactic", ""), p.get("summary", ""),
                                  consequence, target, steps, impacts, E, L, Rc)
        self._cache[key] = res
        return res

    # ------------------------------------------------------------ runtime risk
    def evidence(self, score_ratio: float) -> tuple[float, float]:
        alpha = max(0.0, float(score_ratio) - 1.0)
        a_bar = min(1.0, math.log1p(alpha) / math.log1p(self.cfg["alpha_saturation"]))
        return (1.0 + a_bar) / 2.0, alpha

    def risk(self, probs: dict[str, float], k1_alarm: bool, score_ratio: float,
             target: str | None = None) -> RiskResult:
        folded: dict[str, float] = {}
        for c, p in probs.items():
            if c == NORMAL and k1_alarm:
                c = UNKNOWN
            elif c != NORMAL and c not in self.procedures:
                c = UNKNOWN
            folded[c] = folded.get(c, 0.0) + float(p)
        ev, alpha = self.evidence(score_ratio)
        contrib = {c: p * self.assess(c, target).consequence_risk * ev
                   for c, p in folded.items() if c != NORMAL and p > 0}
        top = max(folded, key=folded.get)
        assessment = None if top == NORMAL else self.assess(top, target)
        return RiskResult(float(min(10.0, sum(contrib.values()))), top, folded, ev, alpha, contrib, assessment)
