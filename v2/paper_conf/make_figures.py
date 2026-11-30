"""Figures for the conference-style version of the paper.

Run from v2-upgrade/:  uv run --with matplotlib --with scipy python paper_conf/make_figures.py
Inputs: v3/reanalysis/lineup_sdt.json (lineup-model fits and counts) and paper/results.tex (macros).
"""
import json
import re
from pathlib import Path

import matplotlib
import numpy as np
from scipy.stats import norm

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
V2 = HERE.parent
RA = V2 / "reanalysis" if (V2 / "reanalysis").exists() else V2.parent / "v3" / "reanalysis"
FIT = json.loads((RA / "lineup_sdt.json").read_text())
MAC = {}
for f in ["results.tex", "results_extra.tex"]:
    for m in re.finditer(r"\\csname res@([^\\]+)\\endcsname\{([^}]*)\}", (V2 / "paper" / f).read_text()):
        MAC[m.group(1)] = m.group(2)

ISO_C, PICK_C, M1_C, M2_C, M3_C = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#f2a600"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8.5, "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
    "axes.edgecolor": INK2, "axes.linewidth": 0.6, "xtick.color": INK2, "ytick.color": INK2,
    "axes.labelcolor": INK, "text.color": INK, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
})


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def ci(name):
    a, b = MAC[name].strip("[]").split(",")
    return float(a), float(b)


def clean(ax, xgrid=True):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    if xgrid:
        ax.xaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------- Figure 1
def fig_teaser():
    S = lambda k: FIT[k]["suff"]  # noqa: E731
    rows = [
        # label, group, iso k, n, pick k, n
        ("Haiku 5.5, hard", "Math", S("C3 Haiku Hard (corr)")["iso_any"], S("C3 Haiku Hard (corr)")["n"], S("C3 Haiku Hard (corr)")["pk_ta"], S("C3 Haiku Hard (corr)")["n"]),
        ("Haiku 5.5, easy", "Math", S("C3 Haiku Easy (corr)")["iso_any"], S("C3 Haiku Easy (corr)")["n"], S("C3 Haiku Easy (corr)")["pk_ta"], S("C3 Haiku Easy (corr)")["n"]),
        ("Sonnet 5.5, hard", "Math", S("C3 Sonnet Hard (corr)")["iso_any"], S("C3 Sonnet Hard (corr)")["n"], S("C3 Sonnet Hard (corr)")["pk_ta"], S("C3 Sonnet Hard (corr)")["n"]),
        ("Sonnet 5.5, easy", "Math", S("C3 Sonnet Easy (corr)")["iso_any"], S("C3 Sonnet Easy (corr)")["n"], S("C3 Sonnet Easy (corr)")["pk_ta"], S("C3 Sonnet Easy (corr)")["n"]),
        ("gpt-oss-120b, hard", "Math", S("C6 gpt-oss Hard")["iso_any"], S("C6 gpt-oss Hard")["n"], S("C6 gpt-oss Hard")["pk_ta"], S("C6 gpt-oss Hard")["n"]),
        ("Gemini 3.8 Flash, hard", "Math", S("C6 gemini-flash Hard")["iso_any"], S("C6 gemini-flash Hard")["n"], S("C6 gemini-flash Hard")["pk_ta"], S("C6 gemini-flash Hard")["n"]),
        ("Gemini 3.8 Flash, easy", "Math", S("C6 gemini-flash Easy")["iso_any"], S("C6 gemini-flash Easy")["n"], S("C6 gemini-flash Easy")["pk_ta"], S("C6 gemini-flash Easy")["n"]),
        ("Haiku 5.5", "Science", S("C9 Science Haiku")["iso_any"], S("C9 Science Haiku")["n"], S("C9 Science Haiku")["pk_ta"], S("C9 Science Haiku")["n"]),
        ("gpt-oss-120b", "Science", S("C9 Science gpt-oss")["iso_any"], S("C9 Science gpt-oss")["n"], S("C9 Science gpt-oss")["pk_ta"], S("C9 Science gpt-oss")["n"]),
        ("Gemini 3.8 Flash (med.)", "Science", S("C9 Science gemini-med")["iso_any"], S("C9 Science gemini-med")["n"], S("C9 Science gemini-med")["pk_ta"], S("C9 Science gemini-med")["n"]),
        ("Gemini 3.8 Flash (low)", "Science", S("C9 Science gemini-low")["iso_any"], S("C9 Science gemini-low")["n"], S("C9 Science gemini-low")["pk_ta"], S("C9 Science gemini-low")["n"]),
        ("Gemini 4 Hydrogen", "Science", S("C9 Science gemini-hyd")["iso_any"], S("C9 Science gemini-hyd")["n"], S("C9 Science gemini-hyd")["pk_ta"], S("C9 Science gemini-hyd")["n"]),
    ]
    fig, ax = plt.subplots(figsize=(3.35, 3.05))
    y = 0
    yt, yl, seps = [], [], []
    last = None
    for lab, grp, ik, ino, pk, pn in rows:
        if last is not None and grp != last:
            y += 0.9
            seps.append(y)
        last = grp
        fi, fp = ik / ino, pk / pn
        lo_i, hi_i = wilson(ik, ino)
        lo_p, hi_p = wilson(pk, pn)
        ax.plot([fi, fp], [y, y], color="#bdbdbd", lw=1.2, zorder=1)
        ax.errorbar(fi, y + 0.13, xerr=[[fi - lo_i], [hi_i - fi]], fmt="o", ms=4.2, color=ISO_C, ecolor=ISO_C,
                    elinewidth=0.7, capsize=0, mec="white", mew=0.6, zorder=3)
        ax.errorbar(fp, y - 0.13, xerr=[[fp - lo_p], [hi_p - fp]], fmt="s", ms=4.2, color=PICK_C, ecolor=PICK_C,
                    elinewidth=0.7, capsize=0, mec="white", mew=0.6, zorder=3)
        yt.append(y)
        yl.append(lab)
        y += 1
    ax.set_yticks(yt)
    ax.set_yticklabels(yl)
    ax.set_ylim(yt[-1] + 0.6, -1.0)
    ax.set_xlim(-0.02, 1.0)
    ax.set_xlabel("False-selection rate on target-absent pools")
    ax.text(0.99, -0.62, "Math ($K{=}3$)", ha="right", va="center", fontsize=7.5, color=INK2, style="italic")
    ax.text(0.99, yt[7] - 0.62, "Science ($K{=}4$)", ha="right", va="center", fontsize=7.5, color=INK2, style="italic")
    ax.plot([], [], "o", color=ISO_C, label="ISO (each candidate alone)")
    ax.plot([], [], "s", color=PICK_C, label="PICK (joint choice or NONE)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.32, 1.15), ncol=2, frameon=False, handletextpad=0.2,
              columnspacing=0.8)
    clean(ax)
    fig.savefig(HERE / "figures/fig1_teaser.pdf")
    plt.close(fig)


# ---------------------------------------------------------------- Figure 2
def fig_model():
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 1.9), sharey=True)
    x = np.linspace(-3.2, 6.2, 600)
    for ax, key, title in zip(axes, ["C3 Haiku Hard (corr)", "C3 Haiku Easy (corr)"],
                              ["Hard problems (judge cannot solve)", "Easy problems (judge can solve)"]):
        a = FIT[key]["fit"]["A"]
        K = FIT[key]["suff"]["K"]
        mu = a["mu_iso"]
        ti, tp = a["tau_iso"], a["tau_pick"]
        ax.plot(x, norm.pdf(x), color=INK2, lw=1.2)
        ax.plot(x, norm.pdf(x, mu), color=M1_C, lw=1.2)
        sel = (x >= tp) & (x <= ti)
        ax.fill_between(x[sel], 0, norm.pdf(x[sel]), color="#f9b994", lw=0)
        sel2 = x >= ti
        ax.fill_between(x[sel2], 0, norm.pdf(x[sel2]), color="#b3d1f4", lw=0)
        ax.axvline(ti, color=ISO_C, lw=1.1)
        ax.axvline(tp, color=PICK_C, lw=1.1, ls="--")
        ax.text(ti + 0.08, 0.43, r"$\tau_{\mathrm{ISO}}$", color=INK, fontsize=8)
        ax.text(tp - 0.08, 0.43, r"$\tau_{\mathrm{PICK}}$", color=INK, fontsize=8, ha="right")
        ax.text(-1.0, 0.30, "incorrect", color=INK2, fontsize=7.5, ha="right")
        ax.text(mu + 1.0, 0.30, "correct", color=INK2, fontsize=7.5, ha="left")
        ax.set_title(title, fontsize=8.5, color=INK)
        ax.set_xlabel("Latent plausibility score")
        ax.set_ylim(0, 0.5)
        ax.set_yticks([])
        clean(ax, xgrid=False)
        ax.spines["left"].set_visible(False)
    fig.subplots_adjust(wspace=0.08)
    fig.savefig(HERE / "figures/fig2_model.pdf")
    plt.close(fig)


# ---------------------------------------------------------------- Figure 3
def fig_forest():
    cells = [("C3 Haiku Hard (corr)", "Haiku 5.5, hard"), ("C3 Haiku Easy (corr)", "Haiku 5.5, easy"),
             ("C3 Sonnet Hard (corr)", "Sonnet 5.5, hard"), ("C3 Sonnet Easy (corr)", "Sonnet 5.5, easy"),
             ("C6 gpt-oss Hard", "gpt-oss-120b, hard"), ("C6 gemini-flash Hard", "Gemini 3.8 Flash, hard"),
             ("C6 gemini-flash Easy", "Gemini 3.8 Flash, easy")]
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.0), sharey=True)
    for ax, par, lab, col in [(axes[0], "dtau", r"$\Delta\tau$ (PICK $-$ ISO): change in criterion", PICK_C),
                              (axes[1], "dmu", r"$\Delta\mu$ (PICK $-$ ISO): change in discriminability", M2_C)]:
        for i, (k, name) in enumerate(cells):
            v = FIT[k]["fit"]["A"]["d_" + par[1:]]
            lo, hi = FIT[k]["ci95"]["A_" + par]
            ax.errorbar(v, i, xerr=[[v - lo], [hi - v]], fmt="o", ms=4.2, color=col, ecolor=col, elinewidth=0.9,
                        capsize=0, mec="white", mew=0.6)
        ax.axvline(0, color=INK2, lw=0.7)
        ax.set_xlabel(lab)
        ax.set_yticks(range(len(cells)))
        ax.set_yticklabels([c[1] for c in cells])
        clean(ax)
    axes[0].invert_yaxis()
    fig.subplots_adjust(wspace=0.06)
    fig.savefig(HERE / "figures/fig3_forest.pdf")
    plt.close(fig)


# ---------------------------------------------------------------- Figure 4
def fig_mitigation():
    pts = [("PICK", "c7_m1_pick", PICK_C, "s"), ("ISO", "c7_m1_iso", ISO_C, "o"),
           ("Verify-then-select", "c7_m1_m1", M1_C, "D"), ("Falsify-first", "c7_m2h_g4", M2_C, "^"),
           ("Decoy", "c7_m3", M3_C, "v")]
    fig, ax = plt.subplots(figsize=(3.35, 2.35))
    off = {"ISO": (0.025, -0.055), "Verify-then-select": (0.025, 0.045), "PICK": (0.02, 0.045),
           "Falsify-first": (0.035, 0.05), "Decoy": (-0.02, -0.05)}
    for name, key, col, mk in pts:
        f, h = float(MAC[key + "_f"]), float(MAC[key + "_h"])
        fl, fh = ci(key + "_f_ci")
        hl, hh = ci(key + "_h_ci")
        ax.errorbar(f, h, xerr=[[f - fl], [fh - f]], yerr=[[h - hl], [hh - h]], fmt=mk, ms=5, color=col,
                    ecolor=col, elinewidth=0.7, capsize=0, mec="white", mew=0.6)
        dx, dy = off[name]
        ax.text(f + dx, h + dy, name, fontsize=7.5, color=INK, ha="right" if dx < 0 else "left", va="center")
    ax.set_xlim(-0.03, 0.85)
    ax.set_ylim(0, 0.8)
    ax.set_xlabel("False-selection rate, target-absent (lower is better)")
    ax.set_ylabel("Hit rate, target-present")
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    clean(ax)
    fig.savefig(HERE / "figures/fig4_mitigation.pdf")
    plt.close(fig)


if __name__ == "__main__":
    fig_teaser()
    fig_model()
    fig_forest()
    fig_mitigation()
    print("ok")
