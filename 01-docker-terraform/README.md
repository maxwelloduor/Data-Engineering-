# Data Engineering Demo

## Yellow, Green, and FHV taxi ETL

The ETL downloads monthly TLC CSV files for Yellow, Green, and FHV taxis and
loads them into PostgreSQL in pandas chunks using SQLAlchemy. Each service is
written to its own table (`yellow_taxi_data`, `green_taxi_data`, or
`fhv_taxi_data`); the original TLC columns are preserved. Each invocation
replaces the destination table on its first non-empty chunk, then appends the
remaining chunks and months in the requested date range.

Start PostgreSQL, Kestra, and pgAdmin:

```powershell
docker compose -f pipeline/docker-compose.yaml up -d
```

Run the previous complete month for both taxi types:

```powershell
docker compose -f pipeline/docker-compose.yaml --profile ingest run --build --rm ingest
```

The local-development password defaults to `root`; do not use it outside a
local environment. `TAXI_PG_PASSWORD` is the only Compose environment
override; if you change it, update `PG_PASSWORD` in the Kestra flow task
environment to the same value before Kestra-triggered ingestion. The loader's
direct-run environment variables are `PG_USER`, `PG_PASSWORD`, `PG_HOST`,
`PG_PORT`, and `PG_DATABASE`; all have defaults (`root`, `root`, `localhost`,
`5432`, and `ny_taxi`), so none are required for the local Compose setup. The
loader needs internet access to download TLC release CSVs. Green monthly data
starts in 2013. The linked FHV release contains 2019 through 2021, so select
its dates explicitly rather than using the default monthly run.

### Schedule and backfill in Kestra

Build the ETL image before starting Kestra tasks:

```powershell
docker compose -f pipeline/docker-compose.yaml --profile ingest build ingest
```

The Compose setup mounts `pipeline/flows` into Kestra's local flow watcher.
After starting the stack and building the ETL image, Kestra loads
`main_de.zoomcamp.yellow_green_taxi.yaml` into the `de.zoomcamp` namespace.
Open `http://localhost:8080` (local login: `admin@kestra.io` / `Admin1234!`).
The schedule runs at 03:00 UTC on the first day of each month and loads the
previous complete month for Yellow and Green by default. For a backfill,
execute the flow manually with inclusive `start_date` and `end_date` values
such as `2020-01-01` and `2020-12-31`; `taxi_types` accepts `yellow`, `green`,
`fhv`, or comma-separated combinations. To load all of FHV 2019, set
`taxi_types` to `fhv`, `start_date` to `2019-01-01`, and `end_date` to
`2019-12-31`. The
Kestra task calls the script baked into the local image and uses the shared
Compose network, so keep the ETL image built and Postgres running.

Postgres is at `localhost:5432` (`root` / local password, database `ny_taxi`),
pgAdmin is at `http://localhost:8085` (`admin@admin.com` / `root`), and Kestra
is at `http://localhost:8080`.

### Run the loader directly

From the project directory, `uv run --project pipeline python pipeline/ingest_data.py --help`
shows all options. With no dates it loads the previous complete month. To load
a specific month in the same style as the original example:

```powershell
uv run --project pipeline python pipeline/ingest_data.py --taxi-types yellow --year 2021 --month 1
```

To load the full FHV 2019 dataset:

```powershell
uv run --project pipeline python pipeline/ingest_data.py --taxi-types fhv --start-date 2019-01-01 --end-date 2019-12-31
```

To load an inclusive date range:

```powershell
uv run --project pipeline python pipeline/ingest_data.py --taxi-types yellow,green --start-date 2020-01-01 --end-date 2020-12-31
```

The standalone parquet demonstration remains available with
`uv run --project pipeline python pipeline/pipeline.py 1`.

### Load FHV into BigQuery

The manual `zoomcamp.06_gcp_taxi` flow now accepts `fhv`. It loads monthly
records into the separate `gcp_dataset.fhv_tripdata` table, with per-month
staging tables named `fhv_tripdata_YYYY_MM` and external tables suffixed
`_ext`. Yellow and Green continue to use their existing tables. The flow's
Kestra keys are aligned with the existing Terraform resources: project
`ny-taxi-456709`, dataset `gcp_dataset`, bucket
`ny-taxi-456709-storage-bucket`, and BigQuery location `us-west1`.

Before running it, execute the `04_gcp_kv` flow and confirm the `GCP_CREDS`
Kestra key still contains valid credentials with BigQuery and Cloud Storage
permissions. Then execute `06_gcp_taxi` with taxi `fhv`, year `2019`, and each
month from `01` through `12`. The final FHV table is separate from the
Yellow/Green tables; rerunning a month replaces only that month's staging
tables and merges only unseen FHV rows into `fhv_tripdata`.

## Terraform

Terraform files are in `Terraform/`. The current configuration uses the
existing `ny-taxi-456709` project, bucket, and BigQuery dataset; it uses Google
Application Default Credentials (ADC), so no JSON service-account key is
needed. In Ubuntu WSL, authenticate ADC with `gcloud auth application-default
login`, then work from the Terraform directory:

```bash
cd /mnt/c/Users/Hawkins/Downloads/Data-Engineering--main/Data-Engineering--main/01-docker-terraform/Terraform
terraform init -backend=false
```

For a fresh local Terraform state, import the existing resources once before
planning:

```bash
terraform import google_storage_bucket.demo-bucket ny-taxi-456709-storage-bucket
terraform import google_bigquery_dataset.demo_dataset projects/ny-taxi-456709/datasets/gcp_dataset
terraform plan
```

The imports only record the existing resources in local Terraform state; they
do not create or modify cloud resources. Protect the local state file and do
not commit it. The current GCP project has billing disabled, so do not apply
plans that create billable resources until billing and cost controls are
reviewed. `.terraform.lock.hcl` is intentionally versioned; Terraform state,
plan files, `.tfvars`, and credential/key files are ignored.
