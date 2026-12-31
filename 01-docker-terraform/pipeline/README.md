# Pipeline

`ingest_data.py` loads monthly NYC TLC Yellow, Green, and FHV taxi CSVs to Postgres
in pandas chunks through SQLAlchemy `to_sql`, preserving the source columns in
separate `yellow_taxi_data`, `green_taxi_data`, and `fhv_taxi_data` tables.
`flows/yellow_green_taxi.yaml` defines a monthly Kestra schedule and manual
date-range inputs. Setup and run commands are in the project [README](../README.md).

When no dates are supplied, the loader uses the previous complete month. To
load a specific month or backfill an inclusive date range:

```powershell
uv run --project . python ingest_data.py --taxi-types yellow,green --start-date 2020-01-01 --end-date 2020-12-31
```

Load the full 2019 FHV release with `--taxi-types fhv --start-date 2019-01-01
--end-date 2019-12-31`. FHV is not included in the default monthly run because
the linked FHV release only covers 2019 through 2021. Green taxi monthly
releases begin in 2013. The separate `pipeline.py` file is still a small
parquet demonstration and is not part of the taxi ETL.
