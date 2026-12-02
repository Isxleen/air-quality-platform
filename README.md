# Poland Air Quality Data Platform

A data engineering project that collects, stores and analyses air quality data for several Polish cities, using weather conditions as explanatory variables.

> **Status: Work in progress.** Phase 1 (air quality ingestion) and Phase 2 (Bronze/Silver/Gold layers, cleaning, validation, tests, idempotent loads) are complete. Weather integration is in progress.

## Research question

Do Polish cities show different pollution patterns depending on the season and weather conditions?

The project aims to explore how air pollution varies across cities and throughout the year, and whether meteorological conditions such as temperature, humidity, wind and precipitation help explain these variations.

## Project objectives

The main objective of this project is to build an end-to-end data pipeline to collect, store, process and analyse air quality and weather data from seven Polish cities.

The specific objectives are:

1. **Data collection:** Retrieve historical and daily air quality data from the Open-Meteo API, and integrate historical weather data for the same locations.
2. **Data storage:** Store the collected data in PostgreSQL, ensuring consistency and preventing duplicate records.
3. **Data processing:** Build a structured data pipeline to clean, validate and transform raw data into reliable analytical datasets.
4. **Pipeline orchestration:** Automate data ingestion and processing workflows using Apache Airflow.
5. **Exploratory analysis:** Identify seasonal and geographical patterns in air pollution and investigate relationships between pollutant concentrations and weather conditions.
6. **Data visualisation:** Develop an interactive dashboard to communicate the main findings.
7. **Predictive analysis:** Explore whether historical pollution and weather data can be used to predict PM2.5 concentrations.

## Cities

The project currently covers seven Polish cities:

- Warsaw
- Kraków
- Wrocław
- Gdańsk
- Poznań
- Katowice
- Łódź

## Data sources

### Air quality

[Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api), based on the CAMS (Copernicus Atmosphere Monitoring Service) model.

### Weather (in progress)

[Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), based on ERA5 reanalysis. ERA5 has a delay of several days, so the daily load for weather will use a lagged date range.

## Variables

### Air quality

| Variable | Description | Unit |
|---|---|---|
| `pm10` | Inhalable particles | µg/m³ |
| `pm2_5` | Fine particles | µg/m³ |
| `carbon_monoxide` | Carbon monoxide | µg/m³ |
| `nitrogen_dioxide` | Nitrogen dioxide (traffic) | µg/m³ |
| `sulphur_dioxide` | Sulphur dioxide (industry) | µg/m³ |
| `ozone` | Ozone | µg/m³ |
| `european_aqi` | European Air Quality Index | Index (no unit) |

All air quality values are hourly and stored in UTC.

### Weather (in progress)

- Temperature
- Relative humidity
- Wind speed
- Precipitation
- Atmospheric pressure

## Architecture

The pipeline follows a Medallion architecture:

```text
Open-Meteo API
      |
      v
Bronze  (raw Parquet, immutable, one file per city and run)
      |
      v
Cleaning  ->  Validation
      |
      v
Silver  (clean data: Parquet + PostgreSQL, idempotent upsert)
      |
      v
Gold  (analytical tables in PostgreSQL, rebuilt with SQL on every run)
```

| Layer | Content | Location |
|---|---|---|
| Bronze | API response as received, plus metadata (`_source`, `_request_params`, `_batch_id`). Files are never overwritten. | `data/bronze/` |
| Silver | Cleaned and validated data. | `data/silver/` and `public.air_quality` |
| Gold | Analytical tables ready for analysis. | PostgreSQL schema `gold` |

If an error-level validation rule fails, Silver is not written, but Bronze is kept so the data can be reprocessed without calling the API again.

### Data quality

**Cleaning** (`processing/cleaning.py`) fixes what is safe to fix:

- Correct types and UTC timestamps.
- Duplicate rows (same city and timestamp) removed.
- Impossible negative values set to `NaN` (never dropped silently: every change is logged).

**Validation** (`processing/validation.py`) checks the data without modifying it. Each rule returns pass/fail with a level:

| Rule | Level |
|---|---|
| Required columns present | error |
| All configured cities present | error |
| No duplicate keys | error |
| No gaps in the hourly series | error |
| Values within plausible ranges | warning |
| Null percentage below threshold | warning |
| Expected rows per city and local day (handles 23/25-hour clock-change days) | warning |

Errors stop the pipeline; warnings are logged.

### Gold tables

Gold is built from Silver with SQL scripts in `sql/gold/`. Each script does `DROP` + `CREATE`, so rebuilding is idempotent. Days are cut using the Polish local time (`Europe/Warsaw`), not UTC.

| Table | Content |
|---|---|
| `gold.air_quality_daily` | Daily means and maxima per city, plus AQI category |
| `gold.air_quality_monthly` | Monthly means per city, season and number of bad-AQI days |
| `gold.city_comparison` | One row per city: overall means, share of bad-AQI days and PM2.5 ranking |

## Project structure

```text
air-quality-platform/
├── config/
│   └── config.yaml                # cities, table names, dates, paths, validation
├── data/
│   ├── bronze/                    # raw Parquet (not versioned)
│   ├── silver/                    # clean Parquet (not versioned)
│   └── gold/                      # reserved for analytical outputs (not versioned)
├── sql/
│   ├── create_tables.sql          # schemas, tables, primary and foreign keys
│   ├── check_load.sql             # sanity checks after a load
│   └── gold/
│       ├── air_quality_daily.sql
│       ├── air_quality_monthly.sql
│       └── city_comparison.sql
├── src/
│   └── air_quality_platform/
│       ├── pipeline.py            # entry point: API -> Bronze -> Silver -> Gold
│       ├── ingestion/
│       │   ├── air_quality_api.py # API extraction
│       │   ├── weather_api.py     # weather extraction (in progress)
│       │   └── bronze.py          # reusable Bronze writer
│       ├── processing/
│       │   ├── cleaning.py        # cleaning functions
│       │   ├── validation.py      # validation rules
│       │   ├── silver.py          # Bronze -> Silver
│       │   └── gold.py            # runs the Gold SQL scripts
│       └── utility/
│           ├── constants.py       # variables, key columns, plausible ranges
│           └── utils.py           # config, DB connection, upsert, SQL runner
├── tests/
│   ├── test_cleaning.py
│   └── test_validation.py
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## Database model

- `cities (city_name PK, latitude, longitude)`
- `air_quality (city_name FK, date, pm10, pm2_5, carbon_monoxide, nitrogen_dioxide, sulphur_dioxide, ozone, european_aqi)`
- `weather (city_name FK, date, temperature, relative_humidity, wind_speed, precipitation, atmospheric_pressure)` (table created, not loaded yet)

The primary key of `air_quality` and `weather` is `(city_name, date)`. Loads use `INSERT ... ON CONFLICT DO UPDATE`, so running the same period twice neither fails nor duplicates rows.

## How to run

### Prerequisites

- Docker and Docker Compose
- [uv](https://docs.astral.sh/uv/) (only to run locally or run the tests)

### 1. Configure environment variables

Create a `.env` file in the project root (it is listed in `.gitignore`):

```text
POSTGRES_DB=air_quality
POSTGRES_USER=<DB_USER>
POSTGRES_PASSWORD=<DB_PASSWORD>
```

### 2. Review the configuration

Everything is configured in `config/config.yaml`; no command-line arguments are needed:

- `cities`: cities and coordinates to collect.
- `air_quality.table_name` and `schema_name`: target table and schema.
- `start_date` / `end_date`: date range to load (optional, see below).
- `paths`: Bronze and Silver folders.
- `validation.max_null_pct`: maximum percentage of nulls allowed per variable.

### 3. Start the database and run the pipeline

```bash
docker compose up --build
```

This will:

1. Start PostgreSQL and create the schemas and tables on the first run, using `sql/create_tables.sql`.
2. Run the pipeline (`air-quality-platform`):
   1. **Bronze:** fetch raw data from the API and save it as Parquet in `data/bronze/`.
   2. **Silver:** read Bronze, clean and validate it, save Parquet in `data/silver/` and upsert into PostgreSQL.
   3. **Gold:** rebuild the analytical tables in the `gold` schema.

To run only the database in the background and launch the pipeline manually:

```bash
docker compose up -d postgres
docker compose run --rm etl
```

To run the pipeline locally instead of in Docker:

```bash
uv sync
uv run air-quality-platform
```

### 4. Check the data load

```bash
docker exec -i air_quality_db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < sql/check_load.sql
```

The credentials are resolved inside the container, so you do not need to export them in your terminal.

To inspect Gold:

```bash
docker exec -i air_quality_db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT * FROM gold.city_comparison ORDER BY pm2_5_rank;"'
```

### 5. Run the tests

```bash
uv run pytest -v
```

### Historical load vs daily load

- When `start_date` and `end_date` are configured, the pipeline loads that historical period.
- If no date range is provided, the pipeline loads the current day in Polish local time.
- The load is idempotent: running the same range twice does not duplicate rows.

### Reset the environment

```bash
docker compose down -v
```

**Note:** This command deletes the persisted database data. Files in `data/` are not deleted.

## Roadmap

- **Phase 1 – Air quality ingestion:** Completed.
- **Phase 1 – Weather ingestion:** In progress (ERA5 archive API, own table and Bronze/Silver flow).
- **Phase 2 – Data processing and storage:** Completed for air quality (Bronze, cleaning, validation, Silver, Gold, tests and idempotent loads). The weather join in Gold will follow weather ingestion.
- **Phase 3 – Pipeline orchestration:** Airflow integration, scheduled executions and retries.
- **Phase 4 – Data analysis:** Exploratory analysis, seasonal patterns, weather correlations and anomaly detection.
- **Phase 5 – Visualisation and machine learning:** Dashboard (Streamlit or Power BI) and PM2.5 prediction model.

## Possible future improvements

- Compare modelled air quality data with real measurements from the GIOŚ API.
- Introduce dbt for SQL-based transformations.
- Pipeline monitoring and alerting.

## Tech stack

- **Language:** Python, SQL
- **Data processing:** pandas
- **API:** Open-Meteo
- **Database:** PostgreSQL
- **Database connectivity:** SQLAlchemy
- **Storage:** Parquet (pyarrow)
- **Testing:** pytest
- **Containers:** Docker and Docker Compose
- **Dependency management:** uv
- **Orchestration (planned):** Apache Airflow
- **Visualisation (planned):** Streamlit or Power BI
- **Transformations (possible future improvement):** dbt

## Results

Early findings from the Gold layer (January 2023 to November 2026, modelled CAMS data):

- **Geography:** Kraków and Katowice have the highest mean PM2.5 (about 23-24 µg/m³), Gdańsk the lowest (about 13 µg/m³).
- **Seasonality:** winter PM2.5 is roughly 2 to 4 times higher than summer in every city, and the effect is stronger in the south (Kraków: about 41 in winter vs 11 in summer) than on the coast (Gdańsk: about 18 vs 7).

The relationship with weather conditions will be analysed once weather data is integrated.