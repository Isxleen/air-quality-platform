DATABASE = "database"
DB_CONNECTION_URL = "db_connection_url"
POSTGRES_USER = "POSTGRES_USER"
POSTGRES_PASSWORD = "POSTGRES_PASSWORD"
TABLE_NAME = "table_name"
SCHEMA_NAME = 'schema_name'

AIR_QUALITY_VARIABLES = [
    "pm10", "pm2_5", "carbon_monoxide",
    "nitrogen_dioxide", "sulphur_dioxide", "ozone", "european_aqi"
]

WEATHER_VARIABLES = [
    "temperature", "relative_humidity", "wind_speed",
    "precipitation", "athmospheric_pressure"
]

KEY_COLUMNS = ["city_name", "date"]

PLAUSIBLE_RANGES = {
    "pm10": (0, 1000),
    "pm2_5": (0, 1000),
    "carbon_monoxide": (0, 50000),
    "nitrogen_dioxide": (0, 1000),
    "sulphur_dioxide": (0, 1000),
    "ozone": (0, 800),
    "european_aqi": (0, 500),
}


