import logging 
from datetime import datetime 
from pathlib import Path
from zoneinfo import ZoneInfo

import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

from air_quality_platform.ingestion.air_quality_api import ingest_air_quality
from air_quality_platform.ingestion.bronze import new_batch_id
from air_quality_platform.processing.silver import process_to_silver
from air_quality_platform.processing.gold import build_gold
from air_quality_platform.utility.constants import (
    AIR_QUALITY_VARIABLES,
    PLAUSIBLE_RANGES,
    SCHEMA_NAME,
)

from air_quality_platform.utility.utils import (
    get_db_engine,
    get_db_connection,
    load_config,
    upsert_dataframe)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def load_cities(engine, schema_name, cities):
    cities_df = pd.DataFrame(
        [{"city_name": name, "latitude": c["latitude"], "longitude": c["longitude"]} 
        for name, c in cities.items()]
    )
    upsert_dataframe(cities_df, engine, schema_name, "cities", ["city_name"])

def build_api_client():
    """Open-Meteo API client with caching and retry."""
    cache_session = requests_cache.CachedSession(".cache", expire_after=3600)
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)

    return openmeteo_requests.Client(session=retry_session)

def main():
    config = load_config(CONFIG_PATH)

    cities = config["cities"]
    schema_name = config["schema_name"]
    table_name = config["air_quality"]["table_name"]
    bronze_dir = config["paths"]["bronze"]
    silver_dir = config["paths"]["silver"]
    max_null_pct = config["validation"]["max_null_pct"]

    today = datetime.now(ZoneInfo("Europe/Warsaw")).date().isoformat()
    start_date = str(config.get("start_date") or today)
    end_date = str(config.get("end_date") or today)
    if start_date > end_date:
        raise ValueError(f"start_date ({start_date}) is bigger than end_date ({end_date})")

    engine = get_db_engine(get_db_connection(config))
    load_cities(engine, schema_name, cities)

    batch_id = new_batch_id()
    logger.info(f"Air quality {start_date} -> {end_date}, batch_id={batch_id}")

    ingest_air_quality(build_api_client(), cities, start_date, end_date, batch_id, bronze_dir)

    process_to_silver(bronze_dir, silver_dir, engine, schema_name, table_name,
                      dataset="air_quality", variables=AIR_QUALITY_VARIABLES,
                        ranges=PLAUSIBLE_RANGES, cities=cities,
                        batch_id=batch_id, start_date=start_date, end_date=end_date, max_null_pct=max_null_pct)

    build_gold(engine, PROJECT_ROOT / "sql")

    logger.info("Pipeline finished successfully.")

    if __name__ == "__main__":
        main()


    

