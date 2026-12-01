import logging 
import pandas as pd

from air_quality_platform.utility.constants import PLAUSIBLE_RANGES, KEY_COLUMNS

logger = logging.getLogger(__name__)

ERROR = "error"
WARNING = "warning"

def make_result(rule, passed, level, detail):
    return {
        "rule": rule,
        "passed": passed,
        "level": level,
        "detail": detail
    }

def check_columns(df, variables):
    """All key and variable columns must exist."""
    missing_columns = [col for col in variables if col not in df.columns]
    if missing_columns:
        return make_result(
            rule="check_columns",
            passed=False,
            level=ERROR,
            detail=f"Missing columns: {', '.join(missing_columns)}"
        )
    return make_result(
        rule="check_columns",
        passed=True,
        level=None,
        detail="All required columns are present."
    )

def check_expected_cities(df, expected_cities):
    """Every city from config.yaml must appear in the data."""
    missing_cities = [city for city in expected_cities 
                      if city not in df['city_name'].unique()]
    if missing_cities:
        return make_result(
            rule="check_expected_cities",
            passed=False,
            level=ERROR,
            detail=f"Missing cities: {', '.join(missing_cities)}"
        )
    return make_result(
        rule="check_expected_cities",
        passed=True,
        level=None,
        detail="All expected cities are present."
    )

def check_no_duplicates(df, key_columns):
    """There must be one row per key (city_name + date)"""
    duplicates = int(df.duplicated(subset=key_columns).sum())
    return make_result("no_duplicate_keys", duplicates == 0, ERROR, f"{duplicates} duplicated rows")

def check_value_ranges(df, ranges):
    """Values outside the range are suspicious (NaN is ignored)."""
    problems = {}
    for var, (low, high) in ranges.items():
        out_of_range = int(((df[var] < low) | (df[var] > high)).sum())
        if out_of_range:
            problems[var] = out_of_range
    return make_result("values_in_range", not problems, WARNING, f"out of range: {problems}")

def check_null_percentage(df, variables, max_null_pct):
    """Each variable may have at most max_null_pct % missing values."""
    problems = {}
    for var in variables:
        pct = df[var].isna().mean() * 100
        if pct > max_null_pct:
            problems[var] = round(pct, 1)
    return make_result("null_percentage", not problems, WARNING, f"above {max_null_pct}%: {problems}")


def check_date_gaps(df):
    """Within each city, consecutive rows must be exactly 1 hour apart."""
    df = df.sort_values(KEY_COLUMNS)
    diffs = df.groupby("city_name")["date"].diff()
    gaps = int((diffs.notna() & (diffs != pd.Timedelta(hours=1))).sum())
    return make_result("no_date_gaps", gaps == 0, ERROR, f"{gaps} gaps in the hourly series")


def expected_hours(day):
    """Hours in a Polish local day: 24, or 23/25 on clock-change days."""
    start = pd.Timestamp(day, tz="Europe/Warsaw")
    end = pd.Timestamp(day + pd.Timedelta(days=1), tz="Europe/Warsaw")
    return int((end.tz_convert("UTC") - start.tz_convert("UTC")) / pd.Timedelta(hours=1))


def check_rows_per_day(df):
    """Each city must have the exact number of hours of each local (Polish) day."""
    local_day = df["date"].dt.tz_convert("Europe/Warsaw").dt.normalize().dt.tz_localize(None).rename("local_day")
    counts = df.groupby(["city_name", local_day]).size()
    expected = counts.index.get_level_values("local_day").map(expected_hours)
    bad = counts[counts.values != expected.values]
    
    return make_result("rows_per_city_day", bad.empty, WARNING, 
                       f"{len(bad)} city-days with wrong row count: {bad.head(5).to_dict()}")


def run_validation(df, variables, ranges, expected_cities, max_null_pct=5):
    """Run every rule, log the results, and raise if any ERROR rule failed."""
    results = [check_columns(df, variables)]
    if not results[0]["passed"]:
        raise ValueError(f"Validation failed: {results[0]['detail']}")

    results += [
        check_expected_cities(df, expected_cities),
        check_no_duplicates(df, KEY_COLUMNS),
        check_value_ranges(df, ranges),
        check_null_percentage(df, variables, max_null_pct),
        check_date_gaps(df),
        check_rows_per_day(df),
    ]

    for r in results:
        if r["passed"]:
            logger.info(f"[PASS] {r['rule']}")
        elif r["level"] == WARNING:
            logger.warning(f"[WARN] {r['rule']}: {r['detail']}")
        else:
            logger.error(f"[FAIL] {r['rule']}: {r['detail']}")

    failed = [r["rule"] for r in results if not r["passed"] and r["level"] == ERROR]
    if failed:
        raise ValueError(f"Validation failed on: {failed}")
    return results


