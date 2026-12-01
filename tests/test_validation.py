import pandas as pd
import pytest

from air_quality_platform.processing.validation import (
    check_columns,
    check_date_gaps,
    check_expected_cities,
    check_no_duplicates,
    check_null_percentage,
    check_rows_per_day,
    check_value_ranges,
    run_validation,
)

VARIABLES = ["pm2_5"]
RANGES = {"pm2_5": (0, 1000)}
CITIES = ["Krakow", "Lodz"]

from air_quality_platform.utility.constants import PLAUSIBLE_RANGES, KEY_COLUMNS

def make_valid_df():
    """A perfect dataset: 2 cities x one full Polish day (24 hourly rows)."""
    hours = pd.date_range("2026-11-01 00:00", periods=24, freq="h", tz="Europe/Warsaw").tz_convert("UTC")
    frames = [pd.DataFrame({"city_name": city, "date": hours, "pm2_5": 10.0}) for city in CITIES]
    return pd.concat(frames, ignore_index=True)


def test_valid_data_passes_everything():
    results = run_validation(make_valid_df(), VARIABLES, RANGES, CITIES)
    assert all(r["passed"] for r in results)


def test_missing_column_fails():
    df = make_valid_df().drop(columns=["pm2_5"])
    assert check_columns(df, VARIABLES)["passed"] is False


def test_missing_city_fails():
    df = make_valid_df()
    df = df[df["city_name"] != "Lodz"]
    assert check_expected_cities(df, CITIES)["passed"] is False


def test_duplicate_keys_fail():
    df = pd.concat([make_valid_df(), make_valid_df().iloc[[0]]], ignore_index=True)
    assert check_no_duplicates(df, KEY_COLUMNS)["passed"] is False

def test_value_out_of_range_is_detected():
    df = make_valid_df()
    df.loc[0, "pm2_5"] = 5000
    assert check_value_ranges(df, RANGES)["passed"] is False


def test_nan_is_not_out_of_range():
    df = make_valid_df()
    df.loc[0, "pm2_5"] = float("nan")
    assert check_value_ranges(df, RANGES)["passed"] is True


def test_null_percentage_above_threshold_fails():
    df = make_valid_df()
    df.loc[:9, "pm2_5"] = float("nan")   # 10 of 48 rows = 20.8%
    assert check_null_percentage(df, VARIABLES, max_null_pct=5)["passed"] is False


def test_null_percentage_below_threshold_passes():
    df = make_valid_df()
    df.loc[0, "pm2_5"] = float("nan")    # 1 of 48 rows = 2.1%
    assert check_null_percentage(df, VARIABLES, max_null_pct=5)["passed"] is True


def test_missing_hour_creates_gap_and_wrong_row_count():
    df = make_valid_df().drop(index=5)   # remove one hour of Krakow
    assert check_date_gaps(df)["passed"] is False
    assert check_rows_per_day(df)["passed"] is False


def test_run_validation_raises_on_error_rule():
    df = make_valid_df().drop(index=5)
    with pytest.raises(ValueError, match="no_date_gaps"):
        run_validation(df, VARIABLES, RANGES, CITIES)


def test_run_validation_does_not_raise_on_warning_only():
    df = make_valid_df()
    df.loc[0, "pm2_5"] = 5000            # only a WARNING rule fails
    results = run_validation(df, VARIABLES, RANGES, CITIES)
    assert any(not r["passed"] for r in results)