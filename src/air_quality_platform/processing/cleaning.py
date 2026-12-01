import logging
import pandas as pd
from air_quality_platform.utility.constants import KEY_COLUMNS

logger = logging.getLogger(__name__)

def convert_types(df, variables):
    """Force the correct data types: UTC datetime, text city name, numeric variables."""
    df = df.copy()
    df["city_name"] = df["city_name"].astype(str)
    df["date"] = pd.to_datetime(df["date"], utc=True)

    for var in variables:
        df[var] = pd.to_numeric(df[var], errors='coerce')

    return df

def remove_duplicates(df, key_columns):
    """ Remove duplicate rows with the same city_name and date, keeping the last one."""
    before = len(df)
    df = df.drop_duplicates(subset=key_columns, keep="last")
    removed = before - len(df)

    if removed:
        logger.warning(f"Removed {removed} rows.")

    return df.reset_index(drop=True)

def set_negatives_to_null(df, variables):
    """ Set negative values to null for the specified variables."""
    df = df.copy()
    for var in variables:
        mask = df[var] < 0
        count = int(mask.sum())
        if count:
            logger.warning(f"{var}: {count} negative values set to NaN.")
            df.loc[mask, var] = float('nan')

    return df

def count_nulls(df, variables):
    """ Log how many missing values each variable has after cleaning."""
    for var in variables:
        nulls = int(df[var].isna().sum())
        if nulls:
            logger.info(f"{var}: {nulls} null values ({nulls / len(df):.1%})")

def clean_air_quality_data(df, variables):
    """ Run all cleaning steps on the air quality DataFrame."""

    logger.info(f"Cleaning {len(df)} rows...")
    df = convert_types(df, variables)
    df = remove_duplicates(df, KEY_COLUMNS)
    df = set_negatives_to_null(df, variables)
    df = df.sort_values(KEY_COLUMNS).reset_index(drop=True)
    count_nulls(df, variables)
    logger.info(f"Cleaning finished: {len(df)} rows")

    return df
