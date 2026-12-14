"""
Does the CIO risk rating at project start predict a cost overrun? (Python version)

Unit: one completed major IT project (fct_project_outcome).
Outcome: cost_overrun_10 = actual cost 10%+ above plan (OMB's yellow threshold).
Predictor: CIO score in force at the project's actual start (1 = high risk ... 5 = low risk).
Controls: log planned cost, project duration, software flag, agency.
Standard errors are clustered by investment, because projects under the same
investment share a CIO rating and a management team, so they are not independent.
"""
import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.metrics import roc_auc_score

con = duckdb.connect("data/federal_it_risk.duckdb", read_only=True)
df = con.sql("select * from fct_project_outcome").df()

df = df[(df.planned_cost_m > 0) & df.duration_days.notna()].copy()
df["y_cost10"] = df.cost_overrun_10.astype(int)
df["y_sched10"] = df.schedule_slip_10.astype(int)
df["log_cost"] = np.log(df.planned_cost_m)
df["log_dur"] = np.log1p(df.duration_days.clip(lower=0))
df["software"] = df.is_software_project.fillna(False).astype(int)
# Main predictor: was the project rated LOW risk (4-5) at start, vs medium/high (1-3)?
# Only 33 projects started under a high (1-2) rating and none of them overran on cost,
# so a separate "High" category is perfectly separated and its estimate is meaningless.
df["rated_low"] = (df.cio_score_at_start >= 4).astype(int)
# Agency fixed effects: agencies with < 20 projects, or with no overruns of either kind,
# are pooled into "Other" (an agency with zero events also causes perfect separation).
g = df.groupby("agency_code").agg(n=("y_cost10", "size"), c=("y_cost10", "sum"), s=("y_sched10", "sum"))
keep = g.index[(g.n >= 20) & (g.c > 0) & (g.s > 0)]
df["agency"] = df.agency_code.where(df.agency_code.isin(keep), "Other")

print(f"n = {len(df)} projects, {df.investment_uii.nunique()} investments, agencies kept: {sorted(keep)}")
print(df.groupby("rated_low")[["y_cost10", "y_sched10"]].agg(["mean", "size"]).round(3))

def fit(formula, y):
    m = smf.logit(formula.format(y=y), data=df).fit(
        disp=False, cov_type="cluster", cov_kwds={"groups": df.investment_uii})
    return m

results = {}
for y in ["y_cost10", "y_sched10"]:
    m0 = fit("{y} ~ rated_low", y)
    m1 = fit("{y} ~ rated_low + log_cost + log_dur + software + C(agency)", y)
    m_score = fit("{y} ~ cio_score_at_start + log_cost + log_dur + software + C(agency)", y)
    auc_rating = roc_auc_score(df[y], m0.predict())
    auc_full = roc_auc_score(df[y], m1.predict())
    print(f"\n=== {y} ===")
    print(m1.summary2().tables[1].loc[lambda t: ~t.index.str.startswith("C(agency)")].round(3))
    or_ = np.exp(m1.params["rated_low"]); lo, hi = np.exp(m1.conf_int().loc["rated_low"])
    print(f"Odds ratio, rated low vs medium/high: {or_:.2f} (95% CI {lo:.2f}-{hi:.2f}), p={m1.pvalues['rated_low']:.3f}")
    print(f"Linear score coef (per point toward LOW risk): OR={np.exp(m_score.params['cio_score_at_start']):.2f}, p={m_score.pvalues['cio_score_at_start']:.3f}")
    print(f"AUC rating only = {auc_rating:.3f}; AUC full model = {auc_full:.3f}")
    results[y] = dict(n=len(df), or_rated_low=or_, ci_lo=lo, ci_hi=hi, p_rated_low=m1.pvalues["rated_low"],
                      or_rated_low_unadjusted=np.exp(m0.params["rated_low"]), p_unadjusted=m0.pvalues["rated_low"],
                      score_or=float(np.exp(m_score.params['cio_score_at_start'])),
                      score_p=float(m_score.pvalues['cio_score_at_start']),
                      auc_rating=auc_rating, auc_full=auc_full)
pd.DataFrame(results).T.round(3).to_csv("outputs/model_results_python.csv")
