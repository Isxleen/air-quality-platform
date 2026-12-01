import logging
from pathlib import Path

import pandas as pd

from air_quality_platform.processing.cleaning import clean_air_quality_data
from air_quality_platform.processing.validation import run_validation
from air_quality_platform.utility.constants import KEY_COLUMNS
from air_quality_platform.utility.utils import upsert_dataframe

logger = logging.getLogger(__name__)


def read_bronze(bronze_dir, dataset, batch_id="*"):
    """Read the Bronze files of one batch (batch_id="*" reads every batch)."""
    pattern = f"city=*/ingestion_date=*/part-{batch_id}.parquet"
    files = sorted((Path(bronze_dir) / dataset).glob(pattern))
    if not files:
        raise FileNotFoundError(f"No Bronze files found for {dataset}, batch {batch_id}")

    # Read file by file so the folder names (city=..., ingestion_date=...) do not become columns
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    logger.info(f"Read {len(files)} Bronze files ({len(df)} rows)")
    return df


def write_silver_parquet(df, silver_dir, dataset, start_date, end_date):
    """Write the clean data. Same date range -> same file name -> overwritten, not duplicated."""
    target_dir = Path(silver_dir) / dataset
    target_dir.mkdir(parents=True, exist_ok=True)
    file_path = target_dir / f"{dataset}_{start_date}_{end_date}.parquet"
    df.to_parquet(file_path, index=False)
    logger.info(f"Silver data written to {file_path}")
    return file_path


def process_to_silver(bronze_dir, silver_dir, engine, schema_name, table_name,
                      dataset, variables, ranges, cities,
                      batch_id, start_date, end_date, max_null_pct):
    """Bronze -> clean -> validate -> Silver (Parquet + Postgres)."""
    df = read_bronze(bronze_dir, dataset, batch_id)

    # Drop the Bronze metadata columns (_source, _batch_id, ...)
    df = df[KEY_COLUMNS + variables]

    df = clean_air_quality_data(df, variables)
    run_validation(df, variables, ranges, cities, max_null_pct) 

    write_silver_parquet(df, silver_dir, dataset, start_date, end_date)
    upsert_dataframe(df, engine, schema_name, table_name, KEY_COLUMNS)