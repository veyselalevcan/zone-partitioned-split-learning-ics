"""XAI report for a pipeline Decision (English).

Every statement is backed by a model output or a fired rule:
  detection      K1 per-feature error shares -> culprit sensors and asset
  classification K2 probabilities and TreeSHAP contributions
  technique      K3 steps on the topology with the status of each weakness (CWE)
  impact         K3 cascade over the graph (probability, path, CVSS-weighted impact)
  risk           K3 decomposition and rule escalation
  reasoning      IFTTT rules that fired
  response       K4 recommendation, rule shield, gate decision, long-term mitigations
"""

from __future__ import annotations

from .gate import AUTONOMOUS, HUMAN
from .k3_graph import Topology
from .pipeline import Decision


def to_dict(d: Decision, topo: Topology, actions: dict) -> dict:
    a = d.risk_result.assessment
    out = {
        "timestamp": d.timestamp, "status": d.status,
        "detection": {"k1_score_over_threshold": round(d.k1_ratio, 3), "k1_alarm": d.k1_alarm,
                      "affected_asset": d.target and topo.name(d.target),
                      "culprit_sensors": [{"sensor": f, "error_share": round(s, 3), "value": round(v, 3),
                                           "normal_median": round(m, 3)} for f, s, v, m in d.culprits]},
        "classification": {"technique": d.technique, "confidence": round(d.k2_conf, 3),
                           "probabilities": {k: round(v, 3) for k, v in sorted(d.probs.items(), key=lambda x: -x[1])},
                           "top_contributions": [{"feature": f, "shap": round(v, 3)} for f, v in d.k2_explanation]},
        "invariants": [{"id": v.id, "kind": v.kind, "evidence": v.evidence, "asset": topo.name(v.asset),
                        "detail": v.detail} for v in d.invariants],
        "hazard_index": round(d.hazard, 3),
        "risk": {"final": round(d.risk, 2), "before_rules": round(d.risk_result.risk, 2),
                 "evidence_factor": round(d.risk_result.evidence_factor, 3),
                 "by_technique": {k: round(v, 2) for k, v in d.risk_result.contributions.items()}},
        "rules": [{"id": r.id, "because": r.conditions, "consequence": r.consequence} for r in d.rules.fired],
        "response": {"action": d.action, "description": actions.get(d.action, {}).get("description", ""),
                     "mode": d.gate.mode, "gate_reasons": d.gate.reasons, "allowed_by_rules": d.rules.allowed,
                     "shield_replaced": d.shield_override,
                     "mitigations": sorted({m for r in d.rules.fired for m in r.mitigations})},
    }
    if a is not None:
        out["technique"] = {
            "id": a.technique, "name": a.name, "tactic": a.tactic, "summary": a.summary, "consequence": a.consequence,
            "exposure": round(a.exposure, 3), "sustainment": round(a.sustainment, 3),
            "consequence_risk": round(a.consequence_risk, 2),
            "steps": [{"technique": s.technique, "name": s.name, "tactic": s.tactic, "from": s.src, "to": s.dst,
                       "weaknesses": [{"asset": w["asset"], "cwe": w["cwe"], "status": w["status"]} for w in s.weaknesses]}
                      for s in a.steps],
            "impacted_assets": [{"asset": topo.name(i.asset), "probability": round(i.probability, 3),
                                 "impact": round(i.impact, 3), "cvss_weighted": round(i.i_w, 3),
                                 "betweenness": round(i.betweenness, 3), "path": i.path, "dims": {k: round(v, 2) for k, v in i.dims.items()}}
                                for i in a.impacts[:6]],
        }
    return out


def narrative(d: Decision, topo: Topology, actions: dict) -> str:
    """Short operator-facing explanation."""
    if d.status == "NORMAL":
        return f"[{d.timestamp}] Normal operation (K1 score {d.k1_ratio:.2f}x threshold)."
    a = d.risk_result.assessment
    lines = []
    cul = ", ".join(f"{f} = {v:.2f} (normal {m:.2f}, {s:.0%} of the error)" for f, s, v, m in d.culprits)
    where = topo.name(d.target) if d.target else "an unlocalised asset"
    if d.status == "K2_ONLY_ALERT":
        lines.append(f"[{d.timestamp}] K2 recognised a known technique while K1 stayed below its threshold.")
    else:
        lines.append(f"[{d.timestamp}] Anomaly detected on {where}: {cul}. K1 score {d.k1_ratio:.1f}x threshold.")
    for v in d.invariants:
        kind = "control-logic" if v.evidence == "control" else "physics"
        lines.append(f"{kind.capitalize()} check {v.id} violated on {topo.name(v.asset)}: {v.detail}.")
    if d.extra.get("untrusted_sensors"):
        lines.append(f"Sensors treated as untrusted for the hazard index: {', '.join(d.extra['untrusted_sensors'])}.")
    if a is not None:
        lines.append(f"Classified as {a.technique} {a.name} (tactic: {a.tactic}) with {d.k2_conf:.0%} confidence. {a.summary}")
        open_w = sorted({f"{w['cwe']} on {topo.name(w['asset'])}" for s in a.steps for w in s.weaknesses if w["status"] == "open"})
        if open_w:
            lines.append("Preconditions still open in the current configuration: " + "; ".join(open_w) + ".")
        casc = ", ".join(f"{topo.name(i.asset)} (p={i.probability:.2f}, impact {i.impact:.2f})" for i in a.impacts[:4])
        lines.append(f"Cascade over the topology: {casc}. Expected consequence: {a.consequence}")
    esc = [r.id for r in d.rules.fired if r.escalate_risk is not None]
    lines.append(f"Risk {d.risk:.1f}/10 (graph-based {d.risk_result.risk:.1f}, evidence factor {d.risk_result.evidence_factor:.2f}"
                 + (f", raised by {', '.join(esc)}" if esc else "") + f"; hazard index {d.hazard:.2f}).")
    for r in d.rules.fired:
        if r.consequence and r.id not in esc:
            lines.append(f"Rule {r.id}: {r.consequence}")
    desc = actions.get(d.action, {}).get("description", "")
    if d.gate.mode == HUMAN:
        lines.append(f"Recommended action: {d.action} ({desc}). Human approval required: {'; '.join(d.gate.reasons)}.")
    elif d.gate.mode == AUTONOMOUS:
        lines.append(f"Action executed autonomously: {d.action} ({desc}); {'; '.join(d.gate.reasons)}.")
    else:
        lines.append("No intervention this step; monitoring continues.")
    if d.shield_override:
        lines.append(f"The rule shield replaced the agent's first choice ({d.shield_override}).")
    mit = sorted({m for r in d.rules.fired for m in r.mitigations})
    if mit:
        lines.append("Long-term mitigations: " + "; ".join(mit) + ".")
    return "\n".join(lines)
