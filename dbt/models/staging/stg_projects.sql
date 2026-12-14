-- One row per project, as reported to the IT Dashboard (current snapshot; no history).
-- Raw file is read as text so nothing is silently coerced; types are set here.
with src as (
    select * from read_csv('../data/raw/itdb_projects_{{ var("snapshot") }}.csv',
                           all_varchar = true, header = true)
)
select
    agencyCode                                   as agency_code,
    agencyName                                   as agency_name,
    currentUII                                   as investment_uii,
    investmentName                               as investment_name,
    investmentType                               as investment_type,
    projectId                                    as project_id,
    projectName                                  as project_name,
    -- The feed uses both "Complete" (older records, no planned figures) and "Completed".
    case projectStatus when 'Complete' then 'Completed (legacy)' else projectStatus end
                                                 as project_status,
    try_cast(softwareProject as boolean)         as is_software_project,
    try_cast(plannedStartDate   as date)         as planned_start_date,
    try_cast(actualStartDate    as date)         as actual_start_date,
    try_cast(plannedEndDate     as date)         as planned_end_date,
    try_cast(projectedEndDate   as date)         as projected_end_date,
    try_cast(actualEndDate      as date)         as actual_end_date,
    try_cast(plannedCost   as double)            as planned_cost_m,     -- $ millions
    try_cast(projectedCost as double)            as projected_cost_m,
    try_cast(actualCost    as double)            as actual_cost_m,
    -- OMB sign convention: (planned - actual) / planned, so NEGATIVE = over budget / late.
    try_cast("costVariance(%)"        as double) as cost_variance_pct,
    try_cast("costVariance($M)"       as double) as cost_variance_m,
    try_cast("scheduleVariance(%)"    as double) as schedule_variance_pct,
    try_cast("scheduleVariance(days)" as double) as schedule_variance_days,
    costVarianceColor                            as cost_variance_color,
    scheduleVarianceColor                        as schedule_variance_color,
    try_cast(updatedTime as timestamp)           as updated_at
from src
