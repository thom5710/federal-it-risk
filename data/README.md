# Data

`raw/` is git-ignored. Fill it with `python scripts/pull_itdashboard.py`, or unzip the dated archive into it. The dbt models expect file names like `raw/itdb_projects_20261214.csv`. Change the `snapshot` var in `dbt/dbt_project.yml` to build from a different pull.

`MANIFEST_20261214.csv` lists the 12 files from the Dec 14, 2026 pull, with row counts and SHA-256 checksums, so anyone can confirm they're working from the same files.

`reference/gao_27_108416_assessments.csv` is the appendix table from GAO-27-108416 (public domain). It has agency, investment title, the April 2025 CIO rating and GAO's assessment for 53 investments.
