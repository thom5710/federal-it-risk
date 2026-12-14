"""
Cross-check against GAO-27-108416 (Oct 7, 2026). GAO independently assessed risk on 53 major
investments and compared it to the April 2025 CIO rating. Its appendix table is saved in
data/reference/gao_27_108416_assessments.csv (52 of 53 matched to a UII by name; SSA
"Benefits Modernization" has no match in the current portfolio feed).

Two checks:
 1. Does our archive reproduce the CIO rating GAO saw? (data validation)
 2. Do investments where GAO saw MORE risk show more reported overruns? (if not, the
    agencies' own variance reporting is missing what GAO found)
Run from the dbt/ folder (the staging views read ../data/raw relative to it).
"""
import difflib
import duckdb
import pandas as pd

LEVEL = {"Low": 5, "Moderately low": 4, "Medium": 3, "Moderately high": 2, "High": 1}
g = pd.read_csv("../data/reference/gao_27_108416_assessments.csv")
g["cio"] = g.cio_rating_apr2025.map(LEVEL)
g["gao"] = g.gao_assessment.str.capitalize().map(LEVEL)
g["gao_saw"] = pd.cut(g.cio - g.gao, [-9, -0.5, 0.5, 9], labels=["less risk", "same", "more risk"])

con = duckdb.connect()
con.sql("attach '../data/federal_it_risk.duckdb' as w (read_only)"); con.sql("use w")
inv = con.sql("select investment_uii, agency_name, investment_title from dim_investment").df()

def match(row):
    cand = inv[inv.agency_name == row.agency]
    hit = difflib.get_close_matches(row.investment_title.lower(),
                                    cand.investment_title.str.lower().tolist(), n=1, cutoff=0.6)
    if hit:
        return cand[cand.investment_title.str.lower() == hit[0]].investment_uii.iloc[0]
    sub = cand[cand.investment_title.str.lower().str.contains(row.investment_title.lower()[:25], regex=False)]
    return sub.investment_uii.iloc[0] if len(sub) else None

g["uii"] = g.apply(match, axis=1)
con.register("g", g)

print(con.sql("""
  with r as (
    select g.cio, (select cio_score from stg_cio_ratings s where s.investment_uii = g.uii
                     and s.rated_date <= date '2025-04-30' order by rated_date desc limit 1) as ours
    from g where uii is not null)
  select count(*) matched, sum((ours = cio)::int) same_rating, sum((ours is null)::int) no_rating_on_file
  from r"""))

print(con.sql("""
  select g.gao_saw, count(distinct g.uii) investments, count(*) completed_projects,
         round(avg((p.cost_variance_pct <= -10)::int) * 100, 1)     as pct_cost_overrun_10,
         round(avg((p.schedule_variance_pct <= -10)::int) * 100, 1) as pct_schedule_slip_10
  from g join stg_projects p on p.investment_uii = g.uii and p.project_status = 'Completed'
  group by 1 order by 1"""))
g.to_csv("../outputs/gao_crosscheck_matched.csv", index=False)
