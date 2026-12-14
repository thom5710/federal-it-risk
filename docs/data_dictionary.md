# Data dictionary: fct_project_outcome

One row per completed major IT project that had a CIO rating on file when it started.

| Column | Meaning |
|---|---|
| project_id, investment_uii, agency_code | Project ID, the investment's unique ID (UII), and the agency code |
| actual_start_date, actual_end_date, duration_days | When the project actually started and finished |
| planned_cost_m, actual_cost_m | Planned and actual cost, in millions of dollars |
| is_software_project | Agency-reported flag |
| cio_score_at_start | CIO rating in place on the start date: 1 high risk to 5 low risk |
| risk_band_at_start | 1-2 High, 3 Medium, 4-5 Low (OMB's grouping) |
| rating_age_days_at_start | How old that rating was on the start date |
| cost_variance_pct, schedule_variance_pct | (planned - actual) / planned x 100. Negative means over budget or late. |
| cost_overrun_10, cost_overrun_30 | Cost variance of -10% or worse, -30% or worse |
| schedule_slip_10 | Schedule variance of -10% or worse |
| any_overrun_10 | Either of the 10% flags |

`fct_cio_rating` has one row per rating event, with the next rating for the same investment and the CV/SV figures that some agencies (in practice only Treasury) type into the rating comment.
