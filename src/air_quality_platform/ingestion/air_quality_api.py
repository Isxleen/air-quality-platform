import openmeteo_requests
import requests_cache
import pandas as pd
from retry_requests import retry
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import logging

from air_quality_platform.utility.constants import (
    AIR_QUALITY_VARIABLES,
)

from air_quality_platform.ingestion.bronze import write_bronze, new_batch_id

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = PROJECT_ROOT / "config" / "config.yaml"
API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


#Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)



def fetch_air_quality_data(city_coords, openmeteo, start_date, end_date):
    """Fetch hourly air quality data for a city from Open-Meteo."""
    params = {
        "latitude": city_coords["latitude"],
        "longitude": city_coords["longitude"],
        "hourly": AIR_QUALITY_VARIABLES,
        "start_date": start_date,
        "end_date": end_date,
        "timezone": "Europe/Warsaw",
    }

    return openmeteo.weather_api(API_URL, params=params)[0]

def build_city_dataframe(response, city_name):
    """Convert the API response into a DataFrame with the required structure."""
    hourly = response.Hourly()
    data = {
        "date": pd.date_range(
            start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
            end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
            freq=pd.Timedelta(seconds=hourly.Interval()),
            inclusive="left",
        ),
        "city_name": city_name,
    }
    for i, var in enumerate(AIR_QUALITY_VARIABLES):
        data[var] = hourly.Variables(i).ValuesAsNumpy()

    return pd.DataFrame(data)
    
def ingest_air_quality(openmeteo, cities, start_date, end_date, batch_id, bronze_dir):
    """Fetch every city and write the raw data to Bronze. Returns the cities that worked."""
    succeeded = []

    for city_name, city_coords in cities.items():
        try:
            response = fetch_air_quality_data(city_coords, openmeteo, start_date, end_date)
            city_df = build_city_dataframe(response, city_name)

            write_bronze(city_df, dataset="air_quality", city_name=city_name,source="open-meteo-air-quality",
                        request_params={"start_date": start_date, "end_date": end_date, "variables": AIR_QUALITY_VARIABLES},
                        batch_id=batch_id,base_path=bronze_dir,
            )
            logger.info(f"{city_name}: {len(city_df)} rows saved to Bronze.")
            succeeded.append(city_name)
        except Exception as e:
            logger.error(f"Error ingesting {city_name}: {e}")

    if not succeeded:
        raise RuntimeError("No air quality data was collected for any city.")
    return succeeded