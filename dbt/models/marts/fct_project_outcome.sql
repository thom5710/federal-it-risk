-- Grain: one completed major IT project. Predictor = CIO rating at start; outcome = final variance.
select
    project_id,
    investment_uii,
    agency_code,
    project_name,
    actual_start_date,
    actual_end_date,
    date_diff('day', actual_start_date, actual_end_date)       as duration_days,
    planned_cost_m,
    actual_cost_m,
    is_software_project,
    cio_score_at_start,
    risk_band_at_start,
    rating_age_days_at_start,
    cost_variance_pct,
    schedule_variance_pct,
    -- OMB convention: a 10%+ deviation is a yellow flag, 30%+ is red. We count OVERRUNS only.
    cost_variance_pct     <= -10                                as cost_overrun_10,
    cost_variance_pct     <= -30                                as cost_overrun_30,
    schedule_variance_pct <= -10                                as schedule_slip_10,
    (cost_variance_pct <= -10 or schedule_variance_pct <= -10)  as any_overrun_10
from {{ ref('int_project_rating_at_start') }}
where cio_score_at_start is not null
