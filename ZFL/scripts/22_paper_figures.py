"""Publication figures from existing result JSONs (no training, no re-evaluation).

Reads only JSON files under ZFL/results/ (plus the fixed cross-zone label file
labels/cross_stage_2015.json, used only to mark cross-zone attacks) and writes
vector PDF + 300-dpi PNG to paper/figures/, plus paper/figures/CAPTIONS.md.

Figures
  fig_architecture       schematic (matplotlib patches only, no data)
  fig_operating_curves   detected (of 36) vs FA/h, B0 B1 B2 M M+inv, mean + seed range
  fig_attack_matrix      per-attack detection at 1 FA/h, share of seeds
  fig_resilience         (a) zone dropout vs H3 bound, (b, c) inversion R^2 at d = 8 / 16
  fig_fl_ablation        (a) Phase 8.3 config - local at 1 FA/h, bootstrap CI, attack-level permutation p
                         (b) C1 convergence of the 2015-site validation loss
  fig_fl_phase6_forest   FedAvg / FedPer (Phase 6 setting) minus local at 1 FA/h (interim figure)
  fig_comm_cost          MB/day in operation, MB per training run

Usage:  python ZFL/scripts/22_paper_figures.py
"""

from __future__ import annotations

import gc
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "ZFL" / "results"
LAB = ROOT / "labels" / "cross_stage_2015.json"
OUT = ROOT / "paper" / "figures"

SEEDS = [42, 43, 44, 45, 46]
PRIMARY = "at_1.0"                       # primary operating point key (1 FA/h)
PRIMARY_FA = float(PRIMARY.split("_")[1])
ZONES = ["Z1", "Z2", "Z3", "Z4", "Z56"]
ZONE_LABEL = {"Z1": "Z1", "Z2": "Z2", "Z3": "Z3", "Z4": "Z4", "Z56": "Z5/6"}

# Okabe-Ito, one colour per variant in every figure
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "verm": "#D55E00", "purple": "#CC79A7", "grey": "#7F7F7F"}
COL = {"B0": OI["black"], "B1": OI["orange"], "B2": OI["sky"], "M": OI["green"],
       "M+inv": OI["blue"], "M-frozen": OI["purple"], "FL": OI["grey"]}
SRC = {"B0": "baselines", "B1": "baselines", "B2": "baselines",
       "M": "vertical", "M+inv": "vertical", "M-frozen": "vertical"}
# reader-facing names (paper, README); code, JSON keys and DESIGN.md keep the short ids
DISP = {"B0": "Central", "B1": "Zone-Local", "B2": "Zone-Local+Inv", "M": "Split-Fusion",
        "M+inv": "Split-Fusion+Inv", "M-frozen": "Frozen-Fusion"}

SINGLE, DOUBLE = 3.5, 7.16
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "legend.fontsize": 8, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5,
    "ytick.major.size": 2.5, "lines.linewidth": 1.2, "pdf.fonttype": 42, "ps.fonttype": 42,
    "savefig.dpi": 300, "figure.dpi": 100,
})

LOG: list[str] = []          # spot-check lines printed at the end
CAP: dict[str, str] = {}     # captions


def load(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def variant(v: str, seed: int, tag: str = "") -> dict:
    """One variant of one seed; the full file is released right after."""
    d = load(RES / f"{SRC[v]}{tag}_seed{seed}.json")
    r = d["variants"][v]
    del d
    gc.collect()
    return r


def save(fig, name: str) -> None:
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print(f"wrote {name}.pdf/.png")


def panel_label(ax, s: str, x: float = -0.02, y: float = 1.0) -> None:
    ax.text(x, y, s, transform=ax.transAxes, fontweight="bold", ha="right", va="bottom")


# --------------------------------------------------------------------------------------
# 1. Architecture schematic
# --------------------------------------------------------------------------------------
def fig_architecture() -> None:
    fig = plt.figure(figsize=(DOUBLE, 3.75))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 52)
    ax.axis("off")

    def box(x0, y0, x1, y1, fc, ec="#333333", lw=0.7, ls="-", r=0.6):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}",
                                    fc=fc, ec=ec, lw=lw, ls=ls))

    def arrow(p0, p1, both=False, color="#333333", lw=0.8, rad=0.0):
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="<|-|>" if both else "-|>", mutation_scale=7,
                                     color=color, lw=lw, shrinkA=0, shrinkB=0,
                                     connectionstyle=f"arc3,rad={rad}"))

    light = {"zone": "#DCEEF9", "sub": "#FFFFFF", "cond": "#EDEDED", "fus": "#FBE3D3",
             "rl": "#D9F0E8", "fl": "#FCEFD2"}

    # plant with zone clients
    box(1, 15, 35, 51.5, "none", ec="#555555", ls="--", lw=0.7)
    ax.text(2, 50.3, "One plant (SWaT 2015): zone clients at L1/L2", va="top", ha="left")
    box(3, 32.6, 33, 47.6, light["zone"])
    ax.text(4, 46.6, "Zone client Z1", va="top", ha="left", fontweight="bold")
    subs = [("LSTM encoder", r"embedding $h_z$"), ("Local LSTM-AE", r"$s_z$, alarm bit"),
            ("Intra-zone invariants", "flags")]
    for i, (a, b) in enumerate(subs):
        y0 = 41.0 - i * 4.0
        box(4.5, y0, 31.5, y0 + 3.3, light["sub"], lw=0.5, r=0.4)
        ax.text(5.3, y0 + 1.65, a, va="center", ha="left")
        ax.text(30.7, y0 + 1.65, r"$\rightarrow$ " + b, va="center", ha="right", color="#333333")
    zy = {"Z1": 40.1}
    for i, z in enumerate(ZONES[1:]):
        y0 = 28.2 - i * 3.9
        box(3, y0, 33, y0 + 3.2, light["zone"])
        ax.text(4, y0 + 1.6, f"Zone client {ZONE_LABEL[z]}", va="center", ha="left", fontweight="bold")
        ax.text(32, y0 + 1.6, "same structure", va="center", ha="right", color="#555555")
        zy[z] = y0 + 1.6

    # conduit
    box(37.5, 15, 52.5, 51.5, light["cond"], ec="#555555")
    ax.text(45, 50.3, "Conduit", va="top", ha="center", fontweight="bold")
    lines = ["per zone, 1 Hz:", r"$h_z$ (d = 8)", r"$s_z$, alarm bit", "invariant flags",
             "", "Split-Fusion+Inv:", "4 raw conduit", "signals"]
    for i, t in enumerate(lines):
        ax.text(45, 47.0 - i * 2.3, t, va="top", ha="center")
    for z in ZONES:
        arrow((33, zy[z]), (37.5, zy[z]))

    # L3 fusion
    box(56, 25, 77, 45, light["fus"])
    ax.text(66.5, 43.8, "L3 fusion F", va="top", ha="center", fontweight="bold")
    for i, t in enumerate(["masked-zone prediction", r"$\rightarrow$ inconsistency $c_z$",
                           "cross-zone invariants", r"$S=\max(s_z, c_z)$", "alarm + zone"]):
        ax.text(66.5, 40.6 - i * 2.9, t, va="top", ha="center")
    arrow((52.5, 35), (56, 35))
    ax.text(54.25, 35.8, "", ha="center")

    # GRAD-RL chain
    ax.text(90, 51.3, "GRAD-RL chain (L3)", va="top", ha="center", fontweight="bold")
    chain = ["Technique (K2)", "Risk (K3)", "PPO policy (K4)", "Rule shield", "Incident manager", "Human gate"]
    bh, step = 4.3, 6.9
    tops = [48.5 - i * step for i in range(len(chain))]
    for t, y1 in zip(chain, tops):
        box(81, y1 - bh, 99, y1, light["rl"])
        ax.text(90, y1 - bh / 2, t, va="center", ha="center")
    for a, b in zip(tops[:-1], tops[1:]):
        arrow((90, a - bh), (90, b))
    arrow((77, 40), (81, tops[0] - bh / 2), rad=0.0)
    # gradients back (split learning): L3 -> conduit -> each zone client
    arrow((56, 27), (52.5, 27), color=OI["verm"], lw=0.8)
    for z in ZONES:
        arrow((37.5, zy[z] - 0.95), (33, zy[z] - 0.95), color=OI["verm"], lw=0.7)
    ax.text(45, 21.5,"gradients back\nto the zones\n(split learning)", ha="center", va="center",
            color=OI["verm"], linespacing=1.3)

    # horizontal FL
    ax.text(1, 13.3, "Cross-campaign (horizontal) FL, one federation per zone z:", va="top", ha="left",
            fontweight="bold")
    sites = ["SWaT 2015", "A10 (Dec 2023)", "A11 (Feb 2026)"]
    xs = [(1, 19.5), (21.5, 36.5), (38.5, 53.5)]
    for s, (x0, x1) in zip(sites, xs):
        box(x0, 1.5, x1, 6.8, light["fl"])
        ax.text((x0 + x1) / 2, 5.5, s, va="center", ha="center")
        ax.text((x0 + x1) / 2, 3.0, "zone-z model", va="center", ha="center", color="#333333")
        arrow(((x0 + x1) / 2, 6.8), ((x0 + x1) / 2, 9.6), both=True)
    ax.plot([10.25, 66.5], [9.6, 9.6], color="#333333", lw=0.8)
    box(56, 1.5, 77, 6.8, light["fl"])
    ax.text(66.5, 5.5, "FedAvg / FedPer server", va="center", ha="center")
    ax.text(66.5, 3.0, "for zone z", va="center", ha="center", color="#333333")
    arrow((66.5, 9.6), (66.5, 6.8), both=True)
    ax.text(53.5, 10.2, "zone-model weights", va="bottom", ha="center", color="#333333")
    save(fig, "fig_architecture")
    CAP["fig_architecture"] = (
        "Zone-partitioned detection and response. Inside one plant, each zone client (Z1-Z5/6) runs an LSTM "
        "encoder, a local LSTM autoencoder and its intra-zone invariants, and sends only the embedding h_z, "
        "the local score s_z with its alarm bit and the invariant flags across the conduit (M+inv adds four "
        "raw conduit signals). The L3 fusion model F predicts each zone from the others (inconsistency c_z, "
        "split learning with gradients back to the zones), evaluates the cross-zone invariants and feeds "
        "the plant score and zone to the GRAD-RL chain (technique, risk, PPO response policy, rule shield, "
        "incident manager, human gate). Orange arrows: gradients returned over the conduit to the zone "
        "clients during split-learning training. Across campaigns, each zone model is federated with the same zone at the "
        "later SWaT campaigns A10 (Dec 2023) and A11 (Feb 2026) (FedAvg or FedPer). Schematic; no data.")


# --------------------------------------------------------------------------------------
# 2. Operating curves
# --------------------------------------------------------------------------------------
def at_fa(curve: list[dict], x: float) -> float:
    """Same rule as zfl/baselines.py at_fa: most sensitive point with fa_per_hour <= x."""
    ok = [c for c in curve if c["fa_per_hour"] <= x]
    return float(len(min(ok, key=lambda c: c["m"])["detected_ids"])) if ok else np.nan


def fig_operating_curves() -> dict:
    variants = ["B0", "B1", "B2", "M", "M+inv"]
    curves = {v: [] for v in variants}
    at1 = {v: [] for v in variants}
    fa_max = 0.0
    for v in variants:
        for s in SEEDS:
            r = variant(v, s)
            curves[v].append([{k: c[k] for k in ("m", "fa_per_hour", "detected_ids")} for c in r["curve"]])
            at1[v].append(r[PRIMARY]["detected"])
            fa_max = max(fa_max, max(c["fa_per_hour"] for c in r["curve"]))
            del r
    grid = np.unique(np.concatenate([np.geomspace(0.1, fa_max, 500), [PRIMARY_FA]]))
    fig, ax = plt.subplots(figsize=(SINGLE, 2.55))
    out = {}
    for v in variants:
        Y = np.array([[at_fa(c, x) for x in grid] for c in curves[v]])
        ok = ~np.isnan(Y).any(0)
        mean, lo, hi = Y.mean(0), Y.min(0), Y.max(0)
        # consistency with the stored primary point
        i1 = int(np.where(grid == PRIMARY_FA)[0][0])
        assert np.allclose(Y[:, i1], at1[v]), (v, Y[:, i1], at1[v])
        out[v] = (float(np.mean(at1[v])), float(np.min(at1[v])), float(np.max(at1[v])))
        ax.fill_between(grid[ok], lo[ok], hi[ok], step="post", color=COL[v], alpha=0.15, lw=0)
        ax.step(grid[ok], mean[ok], where="post", color=COL[v], lw=1.2, label=DISP[v])
        # B0 is drawn as a larger ring so it stays visible when another variant sits on the same value
        ax.plot([PRIMARY_FA], [out[v][0]], "o", ms=6.5 if v == "B0" else 4, color=COL[v],
                mfc="white" if v == "B0" else COL[v], mec=COL[v] if v == "B0" else "white",
                mew=1.0 if v == "B0" else 0.6, zorder=4 if v == "B0" else 5)
        LOG.append(f"operating curve {v}: detected at {PRIMARY_FA} FA/h mean {out[v][0]:.1f} "
                   f"(seeds {at1[v]})")
    ax.axvline(PRIMARY_FA, color="#999999", lw=0.6, ls="--", zorder=0)
    ax.text(PRIMARY_FA / 1.05, 12.3, f"{PRIMARY_FA:g} FA/h", va="bottom", ha="right", color="#555555")
    ax.set_xscale("log")
    ax.set_xlim(0.1, fa_max)
    ax.set_xticks([0.1, 0.2, 0.5, 1, 2, 5])
    ax.set_xticklabels(["0.1", "0.2", "0.5", "1", "2", "5"])
    ax.set_ylim(12, 36.5)
    ax.set_yticks([12, 16, 20, 24, 28, 32, 36])
    ax.set_xlabel("False alarms per hour (attack-period normal)")
    ax.set_ylabel("Attacks detected (of 36)")
    ax.grid(axis="y", color="#E5E5E5", lw=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", ncol=1, handlelength=1.4, borderaxespad=0.2, fontsize=7)
    save(fig, "fig_operating_curves")
    CAP["fig_operating_curves"] = (
        "Operating curves on SWaT 2015: attacks detected (of 36, K1 score plus invariants) against false "
        "alarms per hour on attack-period normal operation, as the threshold multiplier sweeps the 25-point "
        "grid. Each point uses the most sensitive threshold with FA/h at or below the x value. Lines: mean "
        f"over {len(SEEDS)} seeds (42-46); bands: range over seeds. Dots mark the primary operating point "
        f"({PRIMARY_FA:g} FA/h): " + ", ".join(f"{DISP[v]} {out[v][0]:.1f}" for v in variants) + ".")
    return out


# --------------------------------------------------------------------------------------
# 3. Attack matrix
# --------------------------------------------------------------------------------------
def fig_attack_matrix() -> None:
    variants = ["B0", "B1", "B2", "M", "M+inv", "M-frozen"]
    first = variant("B0", SEEDS[0])
    ids = sorted(p["attack"] for p in first["per_attack"])
    del first
    lab = load(LAB)
    doc, meas = set(lab["doc_cross_zone_scored"]), set(lab["measured_cross_zone_scored"])
    either = set(lab["either_cross_zone_scored"])
    assert either == doc | meas
    F = np.zeros((len(variants), len(ids)))
    tot = {}
    for i, v in enumerate(variants):
        cnt = []
        for s in SEEDS:
            det = set(variant(v, s)[PRIMARY]["detected_ids"])
            F[i] += [a in det for a in ids]
            cnt.append(len(det))
        tot[v] = float(np.mean(cnt))
    F /= len(SEEDS)
    n = len(SEEDS)
    # 0/5 = light grey (visible against the white separators); 1/5..5/5 = single-hue blue ramp
    cmap = ListedColormap(np.vstack([matplotlib.colors.to_rgba("#D4D4D4"),
                                     plt.get_cmap("Blues")(np.linspace(0.3, 0.95, n))]))
    norm = BoundaryNorm(np.arange(-0.5 / n, 1 + 1 / n, 1 / n), cmap.N)
    fig = plt.figure(figsize=(DOUBLE, 2.2))
    ax = fig.add_axes([0.165, 0.20, 0.74, 0.62])
    cax = fig.add_axes([0.925, 0.20, 0.012, 0.62])
    ax.imshow(F, aspect="auto", cmap=cmap, norm=norm, interpolation="nearest")
    for k in range(len(ids) + 1):
        ax.axvline(k - 0.5, color="white", lw=0.8)
    for k in range(len(variants) + 1):
        ax.axhline(k - 0.5, color="white", lw=0.8)
    ax.set_yticks(range(len(variants)))
    ax.set_yticklabels([f"{DISP[v]} ({tot[v]:.1f})" for v in variants])
    ax.set_xticks(range(len(ids)))
    ax.set_xticklabels([str(a) for a in ids], fontsize=7)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    # cross-zone marks under the matrix
    for k, a in enumerate(ids):
        if a in doc:
            ax.plot(k, len(variants) + 0.75, marker="s", ms=3.6, color="#333333", clip_on=False)
        if a in meas:
            ax.plot(k, len(variants) + 1.55, marker="o", ms=3.6, mfc="white", mec="#333333", mew=0.8,
                    clip_on=False)
    ax.text(-0.7, len(variants) + 0.75, "cross-zone, documented", ha="right", va="center", fontsize=7)
    ax.text(-0.7, len(variants) + 1.55, "cross-zone, measured", ha="right", va="center", fontsize=7)
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xlabel("SWaT 2015 attack ID", labelpad=3)
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, ticks=np.arange(0, 1.01, 1 / n))
    cb.ax.set_yticklabels([f"{int(round(t * n))}/{n}" for t in np.arange(0, 1.01, 1 / n)], fontsize=7)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0)
    cb.set_label("Seeds detecting", fontsize=8)
    save(fig, "fig_attack_matrix")
    for v in variants:
        LOG.append(f"attack matrix {v}: mean detected at {PRIMARY} {tot[v]:.1f}")
    xz = {v: float(F[i][[k for k, a in enumerate(ids) if a in either]].sum()) for i, v in enumerate(variants)}
    LOG.append("attack matrix cross-zone (either) mean detected: " + ", ".join(f"{v} {x:.1f}" for v, x in xz.items()))
    CAP["fig_attack_matrix"] = (
        f"Per-attack detection at the primary operating point ({PRIMARY_FA:g} FA/h) for the 36 scored SWaT "
        f"2015 attacks. Cell shade: share of the {n} seeds (42-46) in which the variant detects the attack "
        "(grey: detected in no seed). "
        "Numbers in brackets: mean attacks detected over seeds. Markers below the matrix flag cross-zone "
        f"attacks, documented ({len(doc)}, filled squares) or measured ({len(meas)}, open circles); "
        f"{len(either)} attacks are cross-zone by either rule. Frozen-Fusion is the decoupled-VFL ablation.")


# --------------------------------------------------------------------------------------
# 4. Resilience
# --------------------------------------------------------------------------------------
def clipped_r2(entry: dict) -> float:
    return float(np.clip(np.array(list(entry["per_tag"].values()), float), 0, None).mean())


def fig_resilience() -> None:
    lost, notexp, bound, h3 = ({z: [] for z in ZONES} for _ in range(4))
    r2 = {8: {}, 16: {}}
    for d, tag in ((8, ""), (16, "_d16")):
        per = []
        for s in SEEDS:
            j = load(RES / f"resilience{tag}_seed{s}.json")
            if d == 8:
                for z in ZONES:
                    e = j["d8"][z]
                    lost[z].append(len(e["lost"]))
                    notexp[z].append(len(e["lost_not_explained"]))
                    bound[z].append(len(e["evidence_only_in_zone"]))
                    h3[z].append(bool(e["H3"]))
            per.append({k: {z: clipped_r2(j["d10"]["r2"][k][z]["100%"]) for z in ZONES}
                        for k in ("0", "1", "2")})
            del j
            gc.collect()
        r2[d] = per

    fig = plt.figure(figsize=(DOUBLE, 2.35))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.15, 1.15], wspace=0.32, left=0.06, right=0.995,
                          bottom=0.17, top=0.93)
    ax = fig.add_subplot(gs[0])
    x = np.arange(len(ZONES))
    within = np.array([np.mean(np.array(lost[z]) - np.array(notexp[z])) for z in ZONES])
    beyond = np.array([np.mean(notexp[z]) for z in ZONES])
    ax.bar(x, within, width=0.6, color=COL["M+inv"], alpha=0.85, label="lost, within bound")
    ax.bar(x, beyond, width=0.6, bottom=within, color=OI["verm"], label="lost, beyond bound")
    rng = np.random.default_rng(0)
    for i, z in enumerate(ZONES):
        jit = rng.uniform(-0.17, 0.17, len(SEEDS))
        ax.plot(x[i] + jit, lost[z], "o", ms=2.6, mfc="white", mec="#222222", mew=0.6, zorder=4)
        ax.plot([x[i] - 0.38, x[i] + 0.38], [np.mean(bound[z])] * 2, color="#222222", lw=1.3, zorder=5)
        ax.text(x[i], max(max(lost[z]), np.mean(bound[z])) + 0.35, f"{sum(h3[z])}/{len(SEEDS)}",
                ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels([ZONE_LABEL[z] for z in ZONES])
    ax.set_xlabel("Zone offline")
    ax.set_ylabel(f"Attacks lost at {PRIMARY_FA:g} FA/h")
    ymax = max(max(max(lost[z]), max(bound[z])) for z in ZONES)
    ax.set_ylim(0, ymax + 5.2)
    handles = [Patch(color=COL["M+inv"], alpha=0.85, label="lost, within bound"),
               Patch(color=OI["verm"], label="lost, beyond bound"),
               Line2D([], [], color="#222222", lw=1.3, label="H3 bound (mean)"),
               Line2D([], [], ls="", marker="o", ms=2.6, mfc="white", mec="#222222", label="seed")]
    ax.legend(handles=handles, loc="upper left", ncol=1, fontsize=7, handlelength=1.0,
              columnspacing=0.6, handletextpad=0.4, borderaxespad=0.1)
    panel_label(ax, "a", x=-0.16, y=1.0)

    shades = {"0": "#C6DBEF", "1": "#6BAED6", "2": "#08519C"}
    axes = [fig.add_subplot(gs[1]), fig.add_subplot(gs[2])]
    for ax2, d, lab in zip(axes, (8, 16), ("b", "c")):
        for j, k in enumerate(("0", "1", "2")):
            vals = np.array([[p[k][z] for z in ZONES] for p in r2[d]])
            ax2.bar(x + (j - 1) * 0.27, vals.mean(0), width=0.27, color=shades[k], label=f"k = {k}",
                    yerr=vals.std(0), error_kw={"lw": 0.6, "capsize": 0}, ecolor="#444444")
            for zi, z in enumerate(ZONES):
                if (d, k, z) in {(8, "0", "Z1"), (8, "2", "Z1"), (16, "2", "Z1"), (8, "0", "Z2")}:
                    LOG.append(f"R2 d={d} k={k} {z}: {vals.mean(0)[zi]:.2f} +- {vals.std(0)[zi]:.2f}")
        ax2.axhline(0.5, color="#222222", lw=0.7, ls="--")
        ax2.set_xticks(x)
        ax2.set_xticklabels([ZONE_LABEL[z] for z in ZONES])
        ax2.set_ylim(0, 1.05)
        ax2.set_xlabel(f"Zone (d = {d})")
        ax2.grid(axis="y", color="#E5E5E5", lw=0.5)
        ax2.set_axisbelow(True)
        panel_label(ax2, lab, x=-0.1, y=1.0)
    axes[0].set_ylabel(r"Inversion $R^2$ (zone mean)")
    axes[1].set_yticklabels([])
    axes[0].text(4.45, 0.52, "H5 bound", ha="right", va="bottom", fontsize=7)
    axes[1].legend(title="noise on $h_z$", loc="upper right", ncol=1, fontsize=7, title_fontsize=7,
                   handlelength=1.0, borderaxespad=0.1)
    save(fig, "fig_resilience")
    for z in ZONES:
        LOG.append(f"dropout {z}: lost per seed {lost[z]}, bound {bound[z]}, H3 {sum(h3[z])}/{len(SEEDS)}")
    n_h3 = sum(sum(h3[z]) for z in ZONES)
    CAP["fig_resilience"] = (
        f"Resilience and leakage of M+inv on SWaT 2015 ({len(SEEDS)} seeds, 42-46). (a) Attacks lost at "
        f"{PRIMARY_FA:g} FA/h when one zone is offline, relative to the full model. Bars: mean, split into "
        "losses explained by the pre-set H3 bound (attacks whose evidence lies only in that zone) and losses "
        "beyond it; open circles: seeds; black line: mean bound; numbers: seeds in which H3 holds "
        f"({n_h3} of {len(SEEDS) * len(ZONES)} cases). (b, c) Embedding-inversion R^2 (zone mean of per-tag "
        "R^2 clipped at 0; MLP attacker with all training normal data) for Gaussian noise k = 0, 1, 2 on h_z, "
        "at latent size d = 8 (b) and d = 16 (c); error bars: s.d. over seeds; dashed line: H5 bound 0.5.")


# --------------------------------------------------------------------------------------
# 5. FL: Phase 6 setting forest plot (the Phase 8.3 ablation data is not available locally)
# --------------------------------------------------------------------------------------
def fig_fl_phase6_forest() -> None:
    h = load(RES / "horizontal_summary.json")
    rows = []
    for name, key, dkey in (("FedAvg", "levels", "fed"), ("FedPer", "fedper_vs_local", "new")):
        for lvl in ("4", "16", "full"):
            e = h[key][lvl][PRIMARY]
            rows.append((name, lvl, e["diff"], e["ci95"], e["pooled"]["p"], len(h[key][lvl]["seeds"])))
    del h
    fig, ax = plt.subplots(figsize=(SINGLE, 2.0))
    y = np.arange(len(rows))[::-1].astype(float)
    y[:3] += 0.5
    for yi, (name, lvl, dfx, ci, p, ns) in zip(y, rows):
        c = COL["FL"] if name == "FedAvg" else OI["purple"]
        ax.plot(ci, [yi, yi], color=c, lw=1.2, solid_capstyle="butt")
        ax.plot(dfx, yi, "o" if name == "FedAvg" else "D", ms=4, color=c, mec="white", mew=0.5)
        ax.text(1.02, yi, f"{dfx:+.1f}  p = {p:.2f}".replace("-", "−"), transform=ax.get_yaxis_transform(), va="center",
                ha="left", fontsize=7)
        LOG.append(f"Phase 6 {name} {lvl} h: {dfx:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] p={p:.3f} (n seeds {ns})")
    ax.axvline(0, color="#999999", lw=0.6, ls="--", zorder=0)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{n}, {'full week' if l == 'full' else l + ' h'}" for n, l, *_ in rows])
    ax.set_xlabel(f"FL $-$ local, attacks detected at {PRIMARY_FA:g} FA/h")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    save(fig, "fig_fl_phase6_forest")
    CAP["fig_fl_phase6_forest"] = (
        "Cross-campaign FL in the Phase 6 setting (25 rounds, 1 local epoch): difference in attacks detected "
        f"(of 36) between the federated and the local-only 2015-site model at {PRIMARY_FA:g} FA/h, for 4 h, "
        f"16 h and one week of local normal data. Bars: bootstrap 95 % CI over attacks; p: pooled McNemar over "
        f"{rows[0][5]} seeds (42-46). Interim figure: the Phase 8.3 ablation (C0-C5, C*, C*-fedper) is not "
        "drawn because its per-attack JSONs are not in the results folder.")


# --------------------------------------------------------------------------------------
# 5b. FL ablation (Phase 8.3): forest plot + C1 convergence
# --------------------------------------------------------------------------------------
FL_CONFIGS = [  # (key in phase8_fl_summary.json, key in attack_level_stats.json fl.tests, label)
    ("C0", "C0", "C0"), ("C1", "C1", "C1"), ("C1@25", "C1@25", "C1 @ round 25"),
    ("C1@50", "C1@50", "C1 @ round 50"), ("C2", "C2", "C2"), ("C3", "C3", "C3"),
    ("C4", "C4 (C*)", "C4 = C*"), ("C5", "C5", "C5"), ("C4-fedper", "C*-fedper", "C*-fedper")]
FL_LEVELS = ("4", "16")
FL_STYLE = {"4": {"color": "#222222", "marker": "o", "mfc": "#222222", "ls": "-"},
            "16": {"color": "#8C8C8C", "marker": "s", "mfc": "white", "ls": "--"}}


def fig_fl_ablation() -> None:
    summ = load(RES / "phase8_fl_summary.json")
    tests = summ["tests"]
    conv_mean = {lev: np.array(summ["convergence"][lev]) for lev in FL_LEVELS}
    del summ
    al = load(RES / "attack_level_stats.json")["fl"]["tests"]
    perm = {(str(r["level_h"]), r["config"]): r for r in al if r["point"] == PRIMARY}
    del al
    # per-seed C1 histories (same padding as 21_fl_ablation_stats.py: last value carried forward)
    comp = load(RES / "phase8_fl_compact.json")
    hist = {lev: [comp["C1"][s][f"fedC1-{lev}"]["history"]["site_val_2015"] for s in sorted(comp["C1"])
                  if comp["C1"][s][f"fedC1-{lev}"]["history"]] for lev in FL_LEVELS}
    n_seeds_conv = {lev: len(hist[lev]) for lev in FL_LEVELS}
    del comp
    gc.collect()

    fig = plt.figure(figsize=(DOUBLE, 2.75))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.62, left=0.115, right=0.99, bottom=0.16,
                          top=0.86)
    ax = fig.add_subplot(gs[0])
    y = np.arange(len(FL_CONFIGS))[::-1].astype(float)
    off = {"4": 0.17, "16": -0.17}
    n_tests = None
    for yi, (sk, ak, lab) in zip(y, FL_CONFIGS):
        for lev in FL_LEVELS:
            t = tests[lev][sk][PRIMARY]
            a = perm[(lev, ak)]
            assert abs(a["diff"] - t["diff"]) < 1e-9, (lev, sk, a["diff"], t["diff"])
            n_tests = len(t["seeds"])
            st = FL_STYLE[lev]
            ax.plot(t["ci95"], [yi + off[lev]] * 2, color=st["color"], lw=1.1, solid_capstyle="butt")
            ax.plot(t["diff"], yi + off[lev], st["marker"], ms=3.8, color=st["color"], mfc=st["mfc"], mew=0.9,
                    zorder=4)
            xp = 1.04 if lev == "4" else 1.24
            ax.text(xp, yi, f"{a['perm_p']:.2f}", transform=ax.get_yaxis_transform(), ha="left", va="center",
                    fontsize=7)
            if sk in ("C4", "C1") or (sk == "C4-fedper" and lev == "4"):
                LOG.append(f"FL ablation {sk} {lev} h: {t['diff']:+.1f} [{t['ci95'][0]:+.1f}, {t['ci95'][1]:+.1f}]"
                           f" pooled p={t['pooled']['p']:.3f} perm p={a['perm_p']:.3f}; local {t['local']:.1f}")
    for lev, xp in (("4", 1.04), ("16", 1.24)):
        ax.text(xp, y[0] + 0.85, f"{lev} h", transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontsize=7, fontweight="bold")
    ax.text(1.14, y[0] + 1.6, "permutation p", transform=ax.get_yaxis_transform(), ha="center", va="center",
            fontsize=7)
    ax.axvline(0, color="#999999", lw=0.6, ls="--", zorder=0)
    ax.set_yticks(y)
    ax.set_yticklabels([lab for *_, lab in FL_CONFIGS])
    ax.set_ylim(y[-1] - 0.6, y[0] + 0.6)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(f"Config $-$ local, attacks detected at {PRIMARY_FA:g} FA/h")
    h = [Line2D([], [], color=FL_STYLE[l]["color"], marker=FL_STYLE[l]["marker"], mfc=FL_STYLE[l]["mfc"],
                ms=3.8, lw=1.1, label=f"{l} h of 2015 normal data") for l in FL_LEVELS]
    ax.legend(handles=h, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, fontsize=7, handlelength=1.6,
              columnspacing=1.2, borderaxespad=0.1)
    panel_label(ax, "a", x=-0.27, y=1.0)

    ax2 = fig.add_subplot(gs[1])
    for lev in FL_LEVELS:
        hs = hist[lev]
        n = max(map(len, hs))
        P = np.array([hh + [hh[-1]] * (n - len(hh)) for hh in hs])
        assert np.allclose(P.mean(0), conv_mean[lev]), lev
        r = np.arange(1, n + 1)
        st = FL_STYLE[lev]
        ax2.fill_between(r, P.min(0), P.max(0), color=st["color"], alpha=0.18, lw=0)
        ax2.plot(r, P.mean(0), color=st["color"], ls=st["ls"], lw=1.2, label=f"{lev} h")
        for rr in (1, 25, 50, 100):
            if rr <= n and (rr in (1, 100)):
                LOG.append(f"C1 convergence {lev} h round {rr}: {P.mean(0)[rr - 1]:.3f}")
    ax2.set_xlabel("FL round (C1)")
    ax2.set_ylabel("2015-site validation loss")
    ax2.set_xlim(1, max(len(conv_mean[l]) for l in FL_LEVELS))
    ax2.set_ylim(bottom=0)
    ax2.grid(axis="y", color="#E5E5E5", lw=0.5)
    ax2.set_axisbelow(True)
    ax2.legend(loc="lower left", fontsize=7, title="2015 normal data", title_fontsize=7, handlelength=2.0,
               borderaxespad=0.1)
    panel_label(ax2, "b", x=-0.2, y=1.0)
    save(fig, "fig_fl_ablation")
    CAP["fig_fl_ablation"] = (
        "Cross-campaign FL ablation on SWaT 2015 (2015 site with the later campaigns A10 and A11, per-zone federation). "
        f"(a) Difference in attacks detected (of 36) between each configuration and local-only training at "
        f"{PRIMARY_FA:g} FA/h, with 4 h (filled circles) and 16 h (open squares) of 2015-site normal data. "
        "Bars: bootstrap 95 % CI over attacks of the seed-averaged per-attack difference; numbers on the right: "
        "attack-level sign-flip permutation p. C0: Phase 6 setting (25 rounds); C1: 100 rounds (also "
        "evaluated at rounds 25 and 50); C2/C3: 3/5 local epochs; C4 = C*: equal client weights, chosen on "
        "2015-site validation loss; C5: FedProx; C*-fedper: C4 with a personal output layer. "
        f"{n_tests} seeds (42-46). (b) C1 convergence: 2015-site validation loss per round (mean over zones), "
        f"mean over {n_seeds_conv['4']} seeds with the seed range as band; runs that stopped early keep their "
        "last value.")


# --------------------------------------------------------------------------------------
# 6. Communication cost
# --------------------------------------------------------------------------------------
def fig_comm_cost() -> None:
    c = load(RES / "comm_cost.json")
    MB = 1e6
    op_keys = [("B0", DISP["B0"], "B0"), ("B1", DISP["B1"], "B1"), ("B2", DISP["B2"], "B2"),
               ("M", DISP["M"], "M"), ("M+inv", DISP["M+inv"], "M+inv"),
               ("M_d16", DISP["M"] + " (d = 16)", "M"), ("M_d16+inv", DISP["M+inv"] + " (d = 16)", "M+inv")]
    fig = plt.figure(figsize=(DOUBLE, 2.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.35], wspace=0.75, left=0.17, right=0.985, bottom=0.17,
                          top=0.97)
    ax = fig.add_subplot(gs[0])
    yy = np.arange(len(op_keys))[::-1]
    for yi, (k, lab, ck) in zip(yy, op_keys):
        v = c["operation_bytes_per_day"][k] / MB
        hatch = "////" if "d16" in k else None
        ax.barh(yi, v, height=0.62, color=COL[ck], alpha=0.55 if hatch else 0.9, hatch=hatch,
                edgecolor="white" if hatch else COL[ck], lw=0)
        ax.text(v + 0.8, yi, f"{v:.1f}", va="center", ha="left", fontsize=7)
        LOG.append(f"comm operation {k}: {v:.1f} MB/day")
    ax.set_yticks(yy)
    ax.set_yticklabels([lab for _, lab, _ in op_keys])
    ax.set_xlabel("MB per day in operation")
    ax.set_xlim(0, max(c["operation_bytes_per_day"].values()) / MB * 1.18)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    panel_label(ax, "a", x=-0.33, y=0.98)

    ax2 = fig.add_subplot(gs[1])
    tb, hz = c["training_bytes"], c["horizontal"]
    rows = []                                    # (label, {marker: value}, colour)
    for k, lab, ck in (("B0", DISP["B0"] + " (raw data, once)", "B0"), ("M", "Split-Fusion (+Inv)", "M"),
                       ("M_d16", DISP["M"] + " (d = 16)", "M")):
        v = tb[k]["bytes_mean"] if isinstance(tb[k], dict) else tb[k]
        rows.append((lab, {"run": v / MB}, COL[ck]))
    zero = [k for k in ("B1", "B2") if tb[k] == 0]
    fl = [("fed", "FedAvg C0"), ("fedper", "FedPer C0"), ("fedC1", "C1"), ("fedC2", "C2"), ("fedC3", "C3"),
          ("fedC4", "C* = C4"), ("fedC5", "C5"), ("fedperC4", "C*-fedper")]
    for k, lab in fl:
        rows.append((lab, {lvl: hz[f"{k}-{lvl}"]["bytes_mean"] / MB for lvl in ("4", "16", "full")
                           if f"{k}-{lvl}" in hz}, COL["FL"]))
    mk = {"run": "o", "4": "o", "16": "s", "full": "^"}
    yy = np.arange(len(rows))[::-1].astype(float)
    yy[:3] += 0.6
    dy = {"run": 0.0, "4": 0.2, "16": 0.0, "full": -0.2}    # small vertical offset so equal values stay visible
    for yi, (lab, vals, col) in zip(yy, rows):
        for lvl, v in vals.items():
            ax2.plot(v, yi + dy[lvl], mk[lvl], ms=3.6, color=col, mfc=col if lvl in ("run", "4") else "white",
                     mew=0.9)
            LOG.append(f"comm training {lab} {lvl}: {v:.1f} MB")
    ax2.set_xscale("log")
    ax2.set_yticks(yy)
    ax2.set_yticklabels([r[0] for r in rows])
    ax2.tick_params(axis="y", length=0)
    ax2.spines["left"].set_visible(False)
    ax2.set_xlabel("MB per training run (log scale)")
    ax2.grid(axis="x", color="#E5E5E5", lw=0.5, which="major")
    ax2.set_axisbelow(True)
    lo = min(min(r[1].values()) for r in rows)
    hi = max(max(r[1].values()) for r in rows)
    ax2.set_xlim(lo / 1.6, hi * 1.6)
    ax2.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax2.xaxis.set_minor_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v:g}" if str(int(round(v)))[0] in "25" else ""))
    if zero:
        ax2.text(0.99, 0.56, f"{' and '.join(DISP[z] for z in zero)}:\n0 MB (zones train locally)",
                 transform=ax2.transAxes, ha="right", va="center", fontsize=7, color="#333333")
    h = [Line2D([], [], ls="", marker="o", ms=4, color=COL["FL"], label="4 h"),
         Line2D([], [], ls="", marker="s", ms=4, color=COL["FL"], mfc="white", label="16 h"),
         Line2D([], [], ls="", marker="^", ms=4, color=COL["FL"], mfc="white", label="full week")]
    ax2.legend(handles=h, loc="lower right", fontsize=7, handletextpad=0.3, borderaxespad=0.2,
               title="FL local data", title_fontsize=7)
    panel_label(ax2, "b", x=-0.27, y=0.98)
    save(fig, "fig_comm_cost")
    CAP["fig_comm_cost"] = (
        "Communication cost on SWaT 2015 (float32, no compression or protocol overhead). (a) Bytes per day "
        "in operation for each variant; hatched: latent size d = 16. (b) Bytes per training run: B0 sends the "
        "raw training data once; M is split learning (upper bound over the epochs actually run, mean over "
        f"{len(c['seeds'])} seeds); FL configurations count all 5 zones and 3 clients, upload and download, "
        "for the rounds actually run, at 4 h, 16 h and (C0 only) one week of 2015-site normal data.")
    del c


def write_captions() -> None:
    order = ["fig_architecture", "fig_operating_curves", "fig_attack_matrix", "fig_resilience",
             "fig_fl_ablation", "fig_fl_phase6_forest", "fig_comm_cost"]
    lines = ["# Draft figure captions", "",
             "Generated by `ZFL/scripts/22_paper_figures.py` from the result JSONs. Numbers in the captions "
             "are computed from the same JSONs as the plots.", ""]
    for k in order:
        if k in CAP:
            lines += [f"## {k}", "", CAP[k], ""]
    (OUT / "CAPTIONS.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote CAPTIONS.md")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_architecture()
    fig_operating_curves()
    fig_attack_matrix()
    fig_resilience()
    fig_fl_ablation()
    fig_fl_phase6_forest()
    fig_comm_cost()
    write_captions()
    print("\nSpot-check values:")
    print("\n".join(LOG))


if __name__ == "__main__":
    main()
