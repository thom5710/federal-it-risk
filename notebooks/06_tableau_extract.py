"""Flat CSV for the Tableau Public dashboard: one row per completed major project,
with readable labels. Tableau Public can't connect to DuckDB, so it gets a CSV."""
import duckdb

con = duckdb.connect("data/federal_it_risk.duckdb", read_only=True)
con.sql("""
  copy (
    select f.project_id, f.project_name, i.agency_name, i.bureau_name, i.investment_title,
           f.actual_start_date, f.actual_end_date, year(f.actual_end_date) as end_year,
           f.planned_cost_m, f.actual_cost_m,
           f.cio_score_at_start,
           case f.cio_score_at_start when 1 then '1 High' when 2 then '2 Moderately high'
                when 3 then '3 Medium' when 4 then '4 Moderately low' else '5 Low' end as cio_rating_at_start,
           f.risk_band_at_start, f.rating_age_days_at_start,
           round(f.cost_variance_pct, 2) as cost_variance_pct,
           round(f.schedule_variance_pct, 2) as schedule_variance_pct,
           f.cost_overrun_10::int as cost_overrun_10,
           f.schedule_slip_10::int as schedule_slip_10,
           (f.schedule_variance_pct = 0)::int as schedule_variance_exactly_zero
    from fct_project_outcome f
    left join dim_investment i using (investment_uii)
    where f.planned_cost_m > 0
  ) to 'outputs/tableau_projects.csv' (header)""")
print(con.sql("select count(*) from read_csv('outputs/tableau_projects.csv')").fetchall())
