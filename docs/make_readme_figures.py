"""Draw the two README overview figures (docs/figures/fig_overview.png, fig_repo_map.png).

All numbers are 5-seed means copied from the result summaries in ZFL/results:
vertical / baselines (Table 3 of the paper), transformer_summary.md, etapr_summary.md,
partition_summary.md, hai_summary.md and hai_extra_summary.md.
Run from the repository root:  python docs/make_readme_figures.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).parent / "figures"

# categorical slots in fixed order (validated palette, light surface)
C = {"Central": "#2a78d6", "Zone-Local": "#eb6834", "Split-Fusion": "#1baf7a",
     "Frozen-Fusion": "#eda100", "Zone-Local+Inv": "#e87ba4", "Split-Fusion+Inv": "#008300"}
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK,
                     "figure.facecolor": SURF, "axes.facecolor": SURF})


def clean(ax, grid="x"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def overview():
    fig, axs = plt.subplots(2, 2, figsize=(11, 7.6))

    # (a) SWaT detection at 1 FA/h, LSTM vs Transformer autoencoders
    ax = axs[0, 0]
    rows = ["Central", "Zone-Local", "Zone-Local+Inv", "Split-Fusion", "Split-Fusion+Inv", "Frozen-Fusion"]
    lstm = [29.2, 20.8, 27.0, 24.8, 29.2, 20.8]
    trf = [30.2, 24.2, 28.2, 28.2, 29.6, None]
    for i, (v, a, b) in enumerate(zip(rows, lstm, trf)):
        y = len(rows) - 1 - i
        if b is not None:
            ax.plot([a, b], [y, y], color=GRID, lw=2, zorder=1)
            ax.scatter(b, y, s=70, facecolor=SURF, edgecolor=C[v], lw=2, zorder=3)
            ax.text(max(a, b) + 0.5, y, f"{a:.1f} / {b:.1f}", va="center", color=INK2, fontsize=8)
        else:
            ax.text(a + 0.5, y, f"{a:.1f}", va="center", color=INK2, fontsize=8)
        ax.scatter(a, y, s=70, color=C[v], edgecolor=SURF, lw=2, zorder=4)
    ax.set_yticks(range(len(rows)), rows[::-1])
    ax.set_xlim(18, 36)
    ax.set_xlabel("attacks detected of 36 at 1 false alarm per hour")
    ax.set_title("(a) SWaT 2015: detection at equal false alarms", loc="left")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color=INK2, ms=8, label="LSTM autoencoders"),
                       Line2D([], [], marker="o", ls="", mfc=SURF, mec=INK2, mew=2, ms=8,
                              label="Transformer autoencoders")],
              loc="lower right", frameon=False, fontsize=8)
    clean(ax)

    # (b) fusion gain: stage zones vs random tag groups
    ax = axs[0, 1]
    names = ["stage\nzones", "R1", "R2", "R3", "R4", "R5"]
    gain = [5.0, 1.6, 2.2, -2.2, 0.8, 0.2]
    cols = [C["Split-Fusion"]] + ["#b9b8b2"] * 5
    ax.bar(range(6), gain, color=cols, width=0.62, edgecolor=SURF, lw=2)
    for i, g in enumerate(gain):
        ax.text(i, g + (0.25 if g >= 0 else -0.25), f"{g:+.1f}", ha="center",
                va="bottom" if g >= 0 else "top", color=INK2, fontsize=8)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.axhline(0.52, color=INK2, lw=1, ls=(0, (3, 3)))
    ax.text(5.45, -0.75, "random mean +0.5 (dashed)", ha="right", color=INK2, fontsize=8)
    ax.set_xticks(range(6), names)
    ax.set_ylim(-3.5, 6.5)
    ax.set_ylabel("Split-Fusion minus Zone-Local (attacks)")
    ax.set_title("(b) Partition ablation: the gain needs the stage zones", loc="left")
    ax.text(0.02, 0.04, "contrast +4.5 [+1.8, +7.4], p = 0.003", transform=ax.transAxes,
            color=INK, fontsize=8)
    clean(ax, "y")

    # (c) HAI: detection vs time in alarm (monotone-branch rule), primary SF point hollow
    ax = axs[1, 0]
    pts = {"Central": (0.079, 29.2), "Zone-Local": (0.285, 35.8), "Split-Fusion": (0.082, 35.4),
           "Frozen-Fusion": (0.327, 36.6)}
    off = {"Central": (0.02, -0.9), "Zone-Local": (0.02, -1.1), "Split-Fusion": (0.02, 0.6),
           "Frozen-Fusion": (0.02, 0.5)}
    for v, (x, y) in pts.items():
        ax.scatter(x * 100, y, s=90, color=C[v], edgecolor=SURF, lw=2, zorder=3)
        ax.text(x * 100 + off[v][0] * 100, y + off[v][1], v, color=INK, fontsize=8)
    ax.scatter(100, 38, s=90, facecolor=SURF, edgecolor=C["Split-Fusion"], lw=2, zorder=3)
    ax.annotate("Split-Fusion, pre-registered rule:\nalways in alarm (degenerate)", (100, 38),
                xytext=(52, 30.5), color=INK2, fontsize=8,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_xlim(-5, 108)
    ax.set_ylim(27, 40)
    ax.set_xlabel("share of normal time in alarm (%)")
    ax.set_ylabel("attacks detected of 38 at 1 FA/h")
    ax.set_title("(c) HAI 20.07: same detection, less time in alarm", loc="left")
    clean(ax, "both")

    # (d) eTaF1 at 1 FA/h, SWaT (LSTM) and HAI (monotone rule)
    ax = axs[1, 1]
    vs = ["Central", "Zone-Local", "Split-Fusion", "Frozen-Fusion", "Split-Fusion+Inv"]
    swat = [0.607, 0.383, 0.524, 0.383, 0.622]
    hai = [0.577, 0.470, 0.628, 0.403, None]
    w = 0.36
    for i, v in enumerate(vs):
        ax.bar(i - w / 2 - 0.01, swat[i], w, color=C[v], edgecolor=SURF, lw=2)
        ax.text(i - w / 2, swat[i] + 0.012, f"{swat[i]:.2f}", ha="center", fontsize=7, color=INK2)
        if hai[i] is not None:
            ax.bar(i + w / 2 + 0.01, hai[i], w, color=C[v], edgecolor=SURF, lw=2, hatch="////", alpha=0.85)
            ax.text(i + w / 2, hai[i] + 0.012, f"{hai[i]:.2f}", ha="center", fontsize=7, color=INK2)
    ax.set_xticks(range(len(vs)), [v.replace("-", "-\n", 1) if "+" in v else v for v in vs], fontsize=8)
    ax.set_ylim(0, 0.75)
    ax.set_ylabel("eTaF1 at 1 FA/h")
    ax.set_title("(d) Range-based score (eTaPR)", loc="left")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=INK2, label="SWaT 2015"),
                       plt.Rectangle((0, 0), 1, 1, facecolor=SURF, edgecolor=INK2, hatch="////",
                                     label="HAI 20.07 (monotone rule)")],
              loc="upper right", frameon=False, fontsize=8, ncol=2)
    clean(ax, "y")

    fig.suptitle("Zone-partitioned split learning for ICS anomaly detection: results at a glance (5 seeds)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(OUT / "fig_overview.png", dpi=160)
    plt.close(fig)


def box(ax, x, y, w, h, title, body, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.015",
                                facecolor=SURF, edgecolor=color, lw=1.6))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.055), w, 0.055, boxstyle="round,pad=0.008,rounding_size=0.015",
                                facecolor=color, edgecolor=color, lw=0))
    ax.text(x + 0.012, y + h - 0.028, title, va="center", color="white", fontsize=9, fontweight="bold")
    ax.text(x + 0.012, y + h - 0.075, body, va="top", color=INK, fontsize=6.9, family="DejaVu Sans Mono",
            linespacing=1.45)


def arrow(ax, x0, y0, x1, y1):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.2))


def repo_map():
    fig, ax = plt.subplots(figsize=(12, 6.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box(ax, 0.01, 0.56, 0.20, 0.38, "Data (not in repo)",
        "SWaT 2015, A10, A11\nWADI A1 (iTrust licence)\nHAI 20.07 (public)\n\npaths set in\nGRAD-RL/configs/swat.yaml\nZFL/zfl/{sites,wadi,hai}.py", "#52514e")
    box(ax, 0.01, 0.06, 0.20, 0.42, "DESIGN.md",
        "protocol fixed before runs\nhypotheses H1-H5\nreading rules and\ndated addenda\n(sections 1-15)\n\ngit history = timestamps", "#6250d6")
    box(ax, 0.26, 0.56, 0.22, 0.38, "GRAD-RL/  (base)",
        "gradrl/   data, K1 LSTM-AE\n          K2 classifier, K3 risk\n          K4 PPO, rule shield\nconfigs/  swat.yaml\nknowledge/ invariants\napi/, dashboard/", C["Central"])
    box(ax, 0.26, 0.06, 0.22, 0.42, "ZFL/zfl/  (this work)",
        "zones.py       IEC 62443 zones\nbaselines.py   Central, Zone-Local\nvertical.py    Split-Fusion, F\ntransformer.py Transformer AE\nhorizontal.py  FedAvg/Prox/Per\nl3_chain.py    response chain\nwadi.py hai.py extra.py", C["Split-Fusion"])
    box(ax, 0.53, 0.06, 0.24, 0.88, "ZFL/scripts/  (run in order)",
        "00      cross-zone labels\n01-05   baselines, split learning\n        (H1, H2)\n06-07   GRAD-RL chain (RQ7)\n08-10   outage, falsified zone,\n        inversion (H3-H5)\n11-14   cross-campaign FL (RQ6)\n15-18   WADI case study\n19-21   traffic, FL ablation\n22, 24  paper figures, RQ7 table\n23      attack-level tests, Holm\n25      clock skew\n26-27   eTaPR, chain actions\n28-29   Transformer check\n30-33   HAI, partition ablation\nrun_*.sh  multi-seed wrappers\ncolab/  FL ablation on GPU", C["Zone-Local"])
    box(ax, 0.82, 0.40, 0.17, 0.54, "ZFL/results/",
        "per-seed JSON\n(seeds 42-46)\n*_summary.md\nFINAL_SUMMARY.md\n\nevery number in\nthe paper comes\nfrom these files", C["Frozen-Fusion"])
    box(ax, 0.82, 0.06, 0.17, 0.28, "docs/figures/",
        "paper figures\nREADME figures\n(make_readme_\n figures.py)", C["Zone-Local+Inv"])
    arrow(ax, 0.21, 0.75, 0.26, 0.75)
    arrow(ax, 0.37, 0.56, 0.37, 0.48)
    arrow(ax, 0.48, 0.27, 0.53, 0.27)
    arrow(ax, 0.21, 0.27, 0.26, 0.27)
    arrow(ax, 0.77, 0.67, 0.82, 0.67)
    arrow(ax, 0.905, 0.40, 0.905, 0.34)
    ax.text(0.01, 0.985, "Repository map: from data to results", fontsize=12, fontweight="bold", color=INK, va="top")
    fig.savefig(OUT / "fig_repo_map.png", dpi=160, bbox_inches="tight", facecolor=SURF)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    overview()
    repo_map()
