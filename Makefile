.PHONY: setup extract test load-dry load dbt-local dbt-build
setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
extract:
	python -m src.pipeline
test:
	python -m pytest -q
load-dry:
	python -m src.load.snowflake_loader --dry-run
load:
	python -m src.load.snowflake_loader
dbt-local:
	test -f dbt/profiles.yml || cp dbt/profiles.yml.example dbt/profiles.yml
	python scripts/load_duckdb.py && cd dbt && dbt build --target duckdb_dev --profiles-dir .
dbt-build:
	test -f dbt/profiles.yml || cp dbt/profiles.yml.example dbt/profiles.yml
	cd dbt && dbt build --target snowflake --profiles-dir .
