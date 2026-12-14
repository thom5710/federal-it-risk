-- One row per CIO risk rating event. 1 = High risk ... 5 = Low risk.
with src as (
    select * from read_csv('../data/raw/itdb_cio_evaluation_history_{{ var("snapshot") }}.csv',
                           all_varchar = true, header = true)
)
select
    agencyCode                                   as agency_code,
    currentUII                                   as investment_uii,
    investmentType                               as investment_type,
    cast(ratedDate as date)                      as rated_date,
    cast(left(cioRating, 1) as integer)          as cio_score,
    -- OMB's own grouping on the dashboard: 1-2 high, 3 medium, 4-5 low.
    case when left(cioRating,1) in ('1','2') then 'High'
         when left(cioRating,1) = '3'        then 'Medium'
         else 'Low' end                          as risk_band,
    comment                                      as cio_comment,
    -- Some agencies paste the variance figures into the comment, e.g. "CV: 2.64% SV: 0.00%".
    try_cast(regexp_extract(comment, 'CV:\s*(-?[0-9.]+)%', 1) as double) as comment_cv_pct,
    try_cast(regexp_extract(comment, 'SV:\s*(-?[0-9.]+)%', 1) as double) as comment_sv_pct,
    latestIndicator = 'Y'                        as is_latest,
    try_cast(updatedTime as timestamp)           as updated_at
from src
