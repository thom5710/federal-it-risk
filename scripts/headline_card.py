"""Headline graphic for the top of the README (4:5 portrait, sized for LinkedIn).

Built only from files already in outputs/, so it runs without the raw IT Dashboard pull:
  outputs/model_results_python.csv   (notebooks/02_logit_python.py)
  outputs/tableau_projects.csv       (notebooks/06_tableau_extract.py)

Usage: python scripts/headline_card.py
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "figures" / "headline_card.png"

# Light, muted palette shared by all my portfolio headline graphics.
BG, INK, INK2, GRID = "#fafaf7", "#1a1a1a", "#5f5f5a", "#e3e2dc"
WARM, CONTEXT, TRACK = "#c0623a", "#a3a29c", "#e8e7e1"
plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]


def wald_ci(odds_ratio, p):
    """95% CI recovered from an odds ratio and its two-sided p-value."""
    se = abs(np.log(odds_ratio)) / norm.ppf(1 - p / 2)
    return np.exp(np.log(odds_ratio) + np.array([-1.96, 1.96]) * se)


def main():
    res = pd.read_csv(ROOT / "outputs" / "model_results_python.csv", index_col=0).loc["y_cost10"]
    proj = pd.read_csv(ROOT / "outputs" / "tableau_projects.csv")
    zero_sched = proj["schedule_variance_exactly_zero"].mean()
    band = (proj.groupby("risk_band_at_start")["cost_overrun_10"].agg(["size", "mean"])
            .reindex(["Low", "Medium", "High"]))

    fig = plt.figure(figsize=(7.2, 9), dpi=200, facecolor=BG)
    fig.text(0.06, 0.955, "Federal IT risk ratings barely predict", fontsize=19, color=INK, fontweight="bold")
    fig.text(0.06, 0.925, "which projects go over budget", fontsize=19, color=INK, fontweight="bold")
    fig.text(0.06, 0.895, f"{int(res['n']):,} completed projects on the federal IT Dashboard, rated by agency CIOs",
             fontsize=10.5, color=INK2)

    fig.text(0.06, 0.815, f"{res['auc_rating']:.2f}", fontsize=40, color=INK, fontweight="bold")
    fig.text(0.06, 0.795, "how well the rating alone sorts\nprojects (0.50 is a coin flip)", fontsize=10, color=INK, va="top")
    fig.text(0.54, 0.815, f"{100 * zero_sched:.1f}%", fontsize=40, color=INK, fontweight="bold")
    fig.text(0.54, 0.795, "of projects report exactly 0%\nschedule variance", fontsize=10, color=INK, va="top")

    # Main chart: odds ratio for a low-risk rating, raw vs within the same agency.
    fig.text(0.06, 0.715, "Inside one agency, the rating starts to mean something", fontsize=13, color=INK, fontweight="bold")
    fig.text(0.06, 0.695, "Odds of a 10%+ cost overrun for projects rated low risk (4 or 5) vs the rest, with 95% intervals",
             fontsize=8.5, color=INK2)
    ax = fig.add_axes([0.08, 0.50, 0.86, 0.16], facecolor=BG)
    raw_lo, raw_hi = wald_ci(res["or_rated_low_unadjusted"], res["p_unadjusted"])
    rows = [("All agencies pooled", res["or_rated_low_unadjusted"], raw_lo, raw_hi, CONTEXT),
            ("Same agency, same size and length", res["or_rated_low"], res["ci_lo"], res["ci_hi"], WARM)]
    for i, (lab, est, lo, hi, c) in enumerate(rows):
        ax.plot([lo, hi], [i, i], color=c, lw=2.5, solid_capstyle="round", zorder=2)
        ax.plot([est], [i], "o", ms=9, color=c, mec=BG, mew=1.5, zorder=3)
        ax.text(0.2, i - 0.32, lab, fontsize=8.5, color=INK, va="center")
        ax.text(hi + 0.06, i, f"{est:.2f}", fontsize=8.5, color=INK, va="center",
                fontweight="bold" if i == 1 else "normal")
    ax.axvline(1, color=INK, lw=1, zorder=1)
    ax.text(1.02, 1.55, "no difference", fontsize=8, color=INK2, va="center")
    ax.text(0.97, -0.75, "◀ fewer overruns", fontsize=8, color=INK2, ha="right")
    ax.text(1.03, -0.75, "more overruns ▶", fontsize=8, color=INK2, ha="left")
    ax.set_xscale("log")
    ax.set_xlim(0.2, 3.5)
    ax.set_xticks([0.25, 0.5, 1, 2], ["0.25", "0.5", "1", "2"])
    ax.minorticks_off()
    ax.set_ylim(1.8, -1.0)
    ax.set_yticks([])
    ax.tick_params(length=0, labelsize=8.5, colors=INK2)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    for s in ax.spines.values():
        s.set_visible(False)

    # Bottom: raw overrun rates by risk band.
    fig.text(0.06, 0.40, "Pooled together, the bands look almost the same", fontsize=13, color=INK, fontweight="bold")
    fig.text(0.06, 0.38, "Share of projects with a 10%+ cost overrun, by the CIO rating when the project started",
             fontsize=8.5, color=INK2)
    bx = fig.add_axes([0.06, 0.16, 0.88, 0.19], facecolor=BG)
    top = 0.15
    for i, (name, r) in enumerate(band.iterrows()):
        bx.barh(i, top, color=TRACK, height=0.38, zorder=1)
        bx.barh(i, r["mean"], color=CONTEXT, height=0.38, zorder=2)
        bx.text(0, i - 0.42, f"Rated {name.lower()} risk  ·  {int(r['size']):,} projects", fontsize=8.5, color=INK, va="center")
        bx.text(top, i - 0.42, f"{100 * r['mean']:.1f}%", fontsize=8.5, color=INK2, va="center", ha="right")
    bx.set_xlim(0, top)
    bx.set_ylim(len(band) - 0.5, -0.8)
    bx.axis("off")

    fig.text(0.06, 0.03, "My read: each agency grades on its own curve, so ratings only compare well within an agency.\n"
             "Source: federal IT Dashboard, archived December 2026. Model and chart: Percy Thomas.", fontsize=7, color=INK2)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, facecolor=BG)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
