"""README figures. Single-series charts: one hue (blue), direct labels, no legend."""
import duckdb, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, INK, INK2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2})

con = duckdb.connect("data/federal_it_risk.duckdb", read_only=True)
d = con.sql("""select cio_score_at_start s, count(*) n, avg(cost_overrun_10::int)*100 r
               from fct_project_outcome where planned_cost_m > 0 group by 1 order by 1""").df()
labels = {1: "1\nHigh", 2: "2\nMod. high", 3: "3\nMedium", 4: "4\nMod. low", 5: "5\nLow"}

fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=200)
bars = ax.bar([labels[s] for s in d.s], d.r, color=BLUE, width=0.6)
for b, r, n in zip(bars, d.r, d.n):
    ax.text(b.get_x() + b.get_width()/2, r + 0.3, f"{r:.1f}%", ha="center", color=INK, fontsize=10)
    ax.text(b.get_x() + b.get_width()/2, -2.6, f"n={n}", ha="center", color=INK2, fontsize=9)
ax.set_ylim(-3.5, max(d.r) + 3)
ax.set_yticks(range(0, int(max(d.r)) + 3, 2))
ax.set_ylabel("Projects 10%+ over budget")
ax.set_xlabel("CIO risk rating when the project started")
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
ax.axhline(0, color=INK2, lw=0.8)
ax.set_title("Projects rated low-risk overran about as often as medium-risk ones",
             loc="left", color=INK, fontsize=12)
fig.text(0.01, 0.01, "Source: IT Dashboard, 1,450 completed major IT projects, snapshot 2026-12-14",
         color=INK2, fontsize=8)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("outputs/figures/overrun_by_rating.png")

# Odds ratio: rated low (4-5) vs medium/high, raw vs within-agency
py = pd.read_csv("outputs/model_results_python.csv", index_col=0).loc["y_cost10"]
fig, ax = plt.subplots(figsize=(7.5, 2.6), dpi=200)
rows = [("Raw comparison", py.or_rated_low_unadjusted, None, None),
        ("Within the same agency\n(+ size, duration, software)", py.or_rated_low, py.ci_lo, py.ci_hi)]
for i, (lab, o, lo, hi) in enumerate(rows):
    y = 1 - i
    if lo is not None: ax.plot([lo, hi], [y, y], color=BLUE, lw=2)
    ax.plot(o, y, "o", color=BLUE, ms=9, mec="white", mew=2)
    ax.text(o, y + 0.22, f"{o:.2f}", ha="center", color=INK, fontsize=10)
ax.axvline(1, color=INK2, lw=0.8, ls="--")
ax.set_yticks([1, 0]); ax.set_yticklabels([r[0] for r in rows], color=INK)
ax.set_xlim(0.2, 1.6); ax.set_ylim(-0.6, 1.6)
ax.set_xlabel("Odds ratio of a 10%+ cost overrun: rated low-risk vs. medium/high")
for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.tight_layout()
fig.savefig("outputs/figures/odds_ratio_low_rating.png")
print("ok")
