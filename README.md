# Do federal CIO risk ratings predict IT project overruns?

![Federal IT risk ratings barely predict which projects go over budget](outputs/figures/headline_card.png)

## The question

Every major federal IT investment has a risk rating from its agency CIO, on a scale from 1 (high risk) to 5 (low risk), and it's published on the IT Dashboard. I wanted to know if those ratings mean anything. If a project starts while its investment is rated low risk, is it actually less likely to go over budget or finish late?

## Data

| Source | What I used | Pulled | Size |
|---|---|---|---|
| [IT Dashboard data feeds](https://itdashboard.gov/data-feeds) (OMB and GSA) | All 12 government-wide IT Portfolio feeds. The analysis uses Projects, CIO Evaluation History and IT Portfolio. | Dec 14, 2026 | 12 CSVs, about 330 MB, 1.8 million rows |
| [GAO-27-108416](https://www.gao.gov/products/gao-27-108416), Oct 7, 2026 | GAO's own risk assessment of 53 major investments, from the report's appendix | Dec 14, 2026 | 53 rows, in `data/reference/` |

In April 2026 OMB said it's sunsetting the IT Dashboard, with no shutdown date. So before doing anything else I downloaded every feed and saved a dated archive with checksums (`data/MANIFEST_20261214.csv` lists every file). The raw files aren't in this repo because they're too big. `scripts/pull_itdashboard.py` pulls them again as long as the site is up.

## Approach

1. Pull and archive. The Data Feeds page is a form with no bulk download link, so the script submits the form once per feed and saves the CSV it gets back.
2. Model the data with dbt and DuckDB. There's a staging view per feed, then `int_project_rating_at_start`, then `fct_project_outcome`, which has one row per completed major IT project. 15 dbt tests run on every build.
3. Line each project up with the rating that was in place on the day it started (a DuckDB ASOF join). This is the part that makes it a test of prediction. If I used the latest rating instead, a CIO could have already downgraded the investment because the project was going badly, and the rating would look smart after the fact.
4. Define an overrun the way OMB does: 10% or more over the planned cost. I also looked at schedule slips of 10% or more. In the feed, variance is (planned minus actual) divided by planned, so a negative number means over budget or late.
5. Fit a logistic regression of overrun on whether the project started under a low-risk rating (4 or 5 vs. 1 to 3), controlling for project size, length, whether it's a software project, and agency. Standard errors are clustered by investment, since projects under the same investment share a rating and a team.
6. Build the same model twice, in Python (statsmodels) and in R (glm with the sandwich package), to compare the two. The coefficients match to three decimal places. The standard errors are off in the third decimal because statsmodels applies a small-sample correction for clustering by default and R's HC0 doesn't.
7. Check against GAO. I matched GAO's 53 investments to the dashboard data (52 matched), checked that my archive shows the same rating GAO saw, and compared reported overruns where GAO thought the CIO had understated the risk.

## Key findings

1. The rating on its own predicts almost nothing. Of 1,450 completed projects, the ones that started under a low-risk rating went over budget about as often as everything else: 9.3% vs. 8.3%. A model with only the rating in it has an AUC of 0.52, which is close to a coin flip.
2. Inside a single agency, the rating does help. Once I control for agency, a low-risk rating goes with about 43% lower odds of a 10%+ cost overrun (odds ratio 0.57, 95% CI 0.34 to 0.95, p = 0.03). It doesn't show a clear effect on schedule. My read is that each agency grades on its own curve, so a 4 at one department doesn't mean the same thing as a 4 at another.
3. The numbers agencies report about themselves look optimistic. GAO rated 24 of the 53 investments riskier than their CIOs did. In the dashboard data, those 24 reported fewer cost overruns (5.0% of 139 projects) than the investments where GAO agreed with the CIO (11.9% of 227). Also, 81% of completed projects report exactly 0% schedule variance. That usually means the plan was rebaselined to match what actually happened.

## Charts

![Share of projects 10%+ over budget, by the CIO rating when the project started](outputs/figures/overrun_by_rating.png)

![Odds ratio for a low-risk rating, before and after controlling for agency](outputs/figures/odds_ratio_low_rating.png)

## How to run it

```bash
pip install -r requirements.txt
make pull       # downloads the feeds into data/raw/ (or unzip the dated archive there)
make build      # dbt models and tests, into data/federal_it_risk.duckdb
make analyze    # Python model, R model, GAO cross-check, charts
```

The R script needs `duckdb`, `DBI`, `sandwich` and `lmtest` from CRAN.

## Limitations and next steps

- The Projects feed only shows each project as it stands today, so I can't watch variance build quarter by quarter. Using the rating at the project's start date is how I work around that.
- Variance is self-reported and probably understated, given how many projects show 0% schedule variance. GAO's assessment is the only independent check, and it covers 53 investments.
- The rating history has gaps. DoD and DOT investments each have only one rating in the feed, from late 2025, so most of their projects fall out of the model. Next I'd try to recover older ratings from Internet Archive snapshots of the dashboard.
- Very few projects started under a high-risk rating (32 rated 1 or 2), so I grouped them with medium.
- The full model's AUC (0.80 for cost) is in-sample and mostly comes from the agency effects. I'd add cross-validation and build a Tableau Public dashboard by agency next.
