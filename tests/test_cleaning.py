import pandas as pd
from air_quality_platform.processing.cleaning import (
    clean_air_quality_data,
        convert_types,
        remove_duplicates,
        set_negatives_to_null,
        count_nulls)    

VARIABLES = ["pm2_5"]

def make_sample_df():
    """Create a sample DataFrame for testing."""
    return pd.DataFrame({
        "city_name": ["Krakow", "Krakow", "Krakow", "Lodz"],
        "date": ["2026-11-01 14:00", "2026-11-01 14:00", "2026-11-01 15:00", "2026-11-01 14:00"],
        "pm2_5": [20.0, 21.5, -3.0, 18.0],
    })

def test_convert_types_makes_dates_utc():
    result = convert_types(make_sample_df(), VARIABLES)
    assert str(result["date"].dt.tz) == "UTC"

def test_convert_types_invalid_number_becomes_nan():
    df = make_sample_df()
    df["pm2_5"] = ["20", "abc", "5", "6"]
    result = convert_types(df, VARIABLES)
    assert pd.isna(result.loc[1, "pm2_5"])


def test_remove_duplicates_keeps_last_row():
    df = convert_types(make_sample_df(), VARIABLES)
    result = remove_duplicates(df, ["city_name", "date"])
    assert len(result) == 3
    krakow_14 = result[(result["city_name"] == "Krakow") & (result["date"].dt.hour == 14)]
    assert krakow_14["pm2_5"].iloc[0] == 21.5


def test_set_negatives_to_null_only_touches_negatives():
    df = convert_types(make_sample_df(), VARIABLES)
    result = set_negatives_to_null(df, VARIABLES)
    assert result["pm2_5"].isna().sum() == 1
    assert result["pm2_5"].min() == 18.0


def test_clean_air_quality_data_full_pipeline():
    result = clean_air_quality_data(make_sample_df(), VARIABLES)
    assert len(result) == 3                     
    assert result["pm2_5"].isna().sum() == 1     
    assert result["city_name"].tolist() == ["Krakow", "Krakow", "Lodz"]  