import json
import logging
import uuid 
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

def new_batch_id() -> str:
    """Identifier shared by every file written in one run."""
    return uuid.uuid4().hex[:12]

def write_bronze(
    df: pd.DataFrame,
    dataset: str,
    city_name: str,
    source: str,
    request_params: dict,
    batch_id: str,
    base_path: str):
    """
    Write raw data to the Bronze layer as an immutable Parquet file.
    Args:
        df: DataFrame containing the raw data to be written.
        dataset: Name of the dataset (e.g., "air_quality", "weather").
        city_name: Name of the city for which the data is being written.
        source: Source of the data (e.g., "openmeteo").
        request_params: Parameters used in the API request.
        batch_id: Unique identifier for the batch of data being written.
        base_path: Base directory where the Bronze data will be stored.
    Returns:
        Path to the written Parquet file.
    """
    ingested_at = pd.Timestamp.now(tz="UTC")

    bronze_df = df.copy()
    bronze_df["ingestion_date"] = ingested_at.date()
    bronze_df["_source"] = source
    bronze_df["_request_params"] = json.dumps(request_params, default=str, sort_keys=True)
    bronze_df["_batch_id"] = batch_id

    target_dir = Path(base_path) / dataset / f"city={city_name}" / f"ingestion_date={ingested_at.date().isoformat()}"
    target_dir.mkdir(parents=True, exist_ok=True)

    file_path = target_dir / f"part-{batch_id}.parquet"
    if file_path.exists():
        raise FileExistsError(f"Bronze files are immutable, refusing to overwrite {file_path}.")

    bronze_df.to_parquet(file_path, index=False, engine="pyarrow")
    logger.info(f"Bronze data written to {file_path} ({len(bronze_df)} rows)")

    return file_path
