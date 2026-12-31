
##
# Generic Dockerfile for dbt image building
##

ARG build_for=linux/amd64

##
# Base image
##
FROM python:3.11-slim-bookworm AS base

ARG dbt_core_ref=dbt-core@v1.0.1
ARG dbt_postgres_ref=dbt-core@v1.0.1
ARG dbt_redshift_ref=dbt-redshift@v1.0.0
ARG dbt_bigquery_ref=dbt-bigquery@v1.0.0
ARG dbt_snowflake_ref=dbt-snowflake@v1.0.0
ARG dbt_spark_ref=dbt-spark@v1.0.0

ARG dbt_spark_version=all
ARG dbt_third_party

# System dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        git \
        ssh-client \
        make \
        build-essential \
        ca-certificates \
        libpq-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Environment
ENV PYTHONIOENCODING=utf-8
ENV LANG=C.UTF-8
ENV GOOGLE_APPLICATION_CREDENTIALS=/.google/credentials/google_credentials.json

# Upgrade Python packaging tools
RUN python -m pip install --upgrade \
    pip setuptools wheel --no-cache-dir

WORKDIR /usr/app/dbt/

VOLUME /usr/app

ENTRYPOINT ["dbt"]

##
# dbt-core
##
FROM base AS dbt-core

RUN python -m pip install --no-cache-dir \
    "git+https://github.com/dbt-labs/${dbt_core_ref}#egg=dbt-core&subdirectory=core"

##
# dbt-postgres
##
FROM base AS dbt-postgres

RUN python -m pip install --no-cache-dir \
    "git+https://github.com/dbt-labs/${dbt_postgres_ref}#egg=dbt-postgres&subdirectory=plugins/postgres"

##
# dbt-redshift
##
FROM base AS dbt-redshift

RUN python -m pip install --no-cache-dir \
    "git+https://github.com/dbt-labs/${dbt_redshift_ref}#egg=dbt-redshift"

##
# dbt-bigquery
##
FROM base AS dbt-bigquery

RUN python -m pip install --no-cache-dir \
    "dbt-bigquery==1.9.2"

##
# dbt-snowflake
##
FROM base AS dbt-snowflake

RUN python -m pip install --no-cache-dir \
    "git+https://github.com/dbt-labs/${dbt_snowflake_ref}#egg=dbt-snowflake"

##
# dbt-spark
##
FROM base AS dbt-spark

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libsasl2-dev \
        gcc \
        unixodbc-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN python -m pip install --no-cache-dir \
    "git+https://github.com/dbt-labs/${dbt_spark_ref}#egg=dbt-spark[${dbt_spark_version}]"

##
# dbt-third-party
##
FROM dbt-core AS dbt-third-party

RUN python -m pip install --no-cache-dir "${dbt_third_party}"
