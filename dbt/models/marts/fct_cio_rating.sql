-- Grain: one CIO rating event, with the next rating for the same investment, so we can ask
-- whether the rating at t lines up with the variance reported at t+1 (comment-parsed CV/SV).
select
    *,
    lead(rated_date)     over w as next_rated_date,
    lead(cio_score)      over w as next_cio_score,
    lead(comment_cv_pct) over w as next_comment_cv_pct,
    lead(comment_sv_pct) over w as next_comment_sv_pct,
    date_diff('day', lag(rated_date) over w, rated_date) as days_since_prev_rating
from {{ ref('stg_cio_ratings') }}
window w as (partition by investment_uii order by rated_date, updated_at)
