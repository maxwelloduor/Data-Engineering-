#!/usr/bin/env python

from datetime import date, timedelta
from typing import Iterator

import click
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from tqdm.auto import tqdm

TAXI_TYPES = ("yellow", "green", "fhv")
TLC_RELEASE_URL = "https://github.com/DataTalksClub/nyc-tlc-data/releases/download"

dtype = {
    "VendorID": "Int64",
    "passenger_count": "Int64",
    "trip_distance": "float64",
    "RatecodeID": "Int64",
    "store_and_fwd_flag": "string",
    "PULocationID": "Int64",
    "DOLocationID": "Int64",
    "payment_type": "Int64",
    "fare_amount": "float64",
    "extra": "float64",
    "mta_tax": "float64",
    "tip_amount": "float64",
    "tolls_amount": "float64",
    "improvement_surcharge": "float64",
    "total_amount": "float64",
    "congestion_surcharge": "float64",
}

PARSE_DATES = {
    "yellow": ["tpep_pickup_datetime", "tpep_dropoff_datetime"],
    "green": ["lpep_pickup_datetime", "lpep_dropoff_datetime"],
    "fhv": ["pickup_datetime", "dropOff_datetime"],
}
PICKUP_COLUMNS = {
    "yellow": "tpep_pickup_datetime",
    "green": "lpep_pickup_datetime",
    "fhv": "pickup_datetime",
}


def iter_months(start: date, end: date) -> Iterator[date]:
    """Yield the first day of each month in the inclusive date range."""
    current = start.replace(day=1)
    last = end.replace(day=1)
    while current <= last:
        yield current
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)


def taxi_url(taxi_type: str, month: date) -> str:
    filename = f"{taxi_type}_tripdata_{month:%Y-%m}.csv.gz"
    return f"{TLC_RELEASE_URL}/{taxi_type}/{filename}"


def previous_complete_month(today: date | None = None) -> tuple[date, date]:
    today = today or date.today()
    end = today.replace(day=1) - timedelta(days=1)
    return end.replace(day=1), end


def ingest_month(
    url: str,
    engine,
    target_table: str,
    taxi_type: str,
    chunksize: int,
    replace_table: bool,
    start_date: date,
    end_date: date,
) -> int:
    df_iter = pd.read_csv(
        url,
        dtype=dtype,
        parse_dates=PARSE_DATES[taxi_type],
        iterator=True,
        chunksize=chunksize,
    )

    first_chunk = True
    rows_loaded = 0
    pickup_column = PICKUP_COLUMNS[taxi_type]
    end_exclusive = pd.Timestamp(end_date + timedelta(days=1))

    for df_chunk in tqdm(df_iter, desc=f"{taxi_type} {url.rsplit('_', 1)[-1]}"):
        pickup_times = pd.to_datetime(df_chunk[pickup_column], errors="coerce")
        df_chunk = df_chunk.loc[
            (pickup_times >= pd.Timestamp(start_date)) & (pickup_times < end_exclusive)
        ]
        if df_chunk.empty:
            continue

        if_exists = "replace" if first_chunk and replace_table else "append"
        df_chunk.to_sql(
            name=target_table,
            con=engine,
            if_exists=if_exists,
            index=False,
        )
        first_chunk = False
        rows_loaded += len(df_chunk)

    return rows_loaded


@click.command()
@click.option("--pg-user", envvar="PG_USER", default="root", show_default=True, help="PostgreSQL user")
@click.option("--pg-pass", envvar="PG_PASSWORD", default="root", show_default=True, help="PostgreSQL password")
@click.option("--pg-host", envvar="PG_HOST", default="localhost", show_default=True, help="PostgreSQL host")
@click.option("--pg-port", envvar="PG_PORT", default=5432, type=int, show_default=True, help="PostgreSQL port")
@click.option("--pg-db", envvar="PG_DATABASE", default="ny_taxi", show_default=True, help="PostgreSQL database name")
@click.option(
    "--taxi-types",
    default="yellow,green",
    show_default=True,
    help="Comma-separated taxi types: yellow, green, fhv, or a combination.",
)
@click.option("--start-date", type=str, default=None)
@click.option("--end-date", type=str, default=None)
@click.option("--year", type=click.IntRange(min=2009), help="Year for a single-month load")
@click.option("--month", type=click.IntRange(min=1, max=12), help="Month for a single-month load")
@click.option("--target-table", help="Custom table name; use with a single taxi type")
@click.option("--chunksize", default=100000, show_default=True, type=click.IntRange(min=1))
def run(
    pg_user: str,
    pg_pass: str,
    pg_host: str,
    pg_port: str,
    pg_db: str,
    taxi_types: str,
    start_date: str | None,
    end_date: str | None,
    year: int | None,
    month: int | None,
    target_table: str | None,
    chunksize: int,
) -> None:
    selected_types = [value.strip().lower() for value in taxi_types.split(",") if value.strip()]
    invalid_types = sorted(set(selected_types) - set(TAXI_TYPES))
    if not selected_types or invalid_types:
        raise click.BadParameter(
            f"choose one or both of: {', '.join(TAXI_TYPES)}",
            param_hint="--taxi-types",
        )
    if target_table and len(selected_types) != 1:
        raise click.BadParameter("--target-table requires exactly one taxi type")
    if (year is None) != (month is None):
        raise click.BadParameter("provide both --year and --month")
    if (start_date or end_date) and (year is not None or month is not None):
        raise click.BadParameter("use either --start-date/--end-date or --year/--month")

    start_date = start_date or None
    end_date = end_date or None
    if (start_date is None) != (end_date is None):
        raise click.BadParameter("provide both --start-date and --end-date")

    if start_date is not None:
        try:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        except ValueError as error:
            raise click.BadParameter("dates must use YYYY-MM-DD format") from error
        if start > end:
            raise click.BadParameter("start date must be on or before end date")
    elif year is not None and month is not None:
        start = date(year, month, 1)
        end = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    else:
        start, end = previous_complete_month()

    engine = create_engine(
        URL.create(
            "postgresql+psycopg",
            username=pg_user,
            password=pg_pass,
            host=pg_host,
            port=pg_port,
            database=pg_db,
        )
    )
    months = list(iter_months(start, end))
    click.echo(f"Loading {', '.join(selected_types)} data from {start} through {end}")
    try:
        for taxi_type in selected_types:
            table = target_table or f"{taxi_type}_taxi_data"
            replace_table = True
            for month_start in months:
                url = taxi_url(taxi_type, month_start)
                rows_loaded = ingest_month(
                    url=url,
                    engine=engine,
                    target_table=table,
                    taxi_type=taxi_type,
                    chunksize=chunksize,
                    replace_table=replace_table,
                    start_date=start,
                    end_date=end,
                )
                if rows_loaded:
                    replace_table = False
                click.echo(f"Loaded {rows_loaded:,} {taxi_type} rows from {month_start:%Y-%m}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    run()
