-- One row per IT investment (current portfolio). Funding columns kept as FY2025 total for sizing.
with src as (
    select * from read_csv('../data/raw/itdb_it_portfolio_{{ var("snapshot") }}.csv',
                           all_varchar = true, header = true)
)
select
    currentUII                                   as investment_uii,
    agencyCode                                   as agency_code,
    agencyName                                   as agency_name,
    bureauName                                   as bureau_name,
    typeOfInvestment                             as investment_type_code,
    investmentTitle                              as investment_title,
    partOfITPortfolio                            as portfolio_part,
    coalesce(try_cast("FY2025 Internal Funding" as double), 0)
      + coalesce(try_cast("FY2025 Contribution" as double), 0) as fy2025_funding_m
from src
