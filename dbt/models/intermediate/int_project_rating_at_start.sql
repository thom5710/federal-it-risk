-- For each completed major project, the CIO rating that was in force when the project
-- started. This is the "lag" that makes the test about PREDICTION: the rating was set
-- before any of the project's own overrun could be reported.
with projects as (
    select * from {{ ref('stg_projects') }}
    where investment_type = 'Major IT Investments'
      and project_status  = 'Completed'          -- legacy "Complete" rows lack planned figures
),
ratings as (select * from {{ ref('stg_cio_ratings') }})
select
    p.*,
    r.rated_date                                  as rating_date_at_start,
    r.cio_score                                   as cio_score_at_start,
    r.risk_band                                   as risk_band_at_start,
    date_diff('day', r.rated_date, p.actual_start_date) as rating_age_days_at_start
from projects p
asof left join ratings r
  on  r.investment_uii = p.investment_uii
  and p.actual_start_date >= r.rated_date        -- latest rating on or before start
