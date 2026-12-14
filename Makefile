# make pull     download and archive the IT Dashboard feeds
# make build    build and test the dbt models in DuckDB
# make analyze  Python model, R model, GAO cross-check, charts
pull:
	python scripts/pull_itdashboard.py
build:
	cd dbt && dbt build --profiles-dir .
analyze:
	python notebooks/02_logit_python.py
	Rscript notebooks/03_logit_r.R
	cd dbt && python ../notebooks/05_gao_crosscheck.py
	python notebooks/04_figures.py
.PHONY: pull build analyze
