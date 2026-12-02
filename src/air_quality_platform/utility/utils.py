import logging
import os
from pathlib import Path

import yaml
from sqlalchemy import create_engine, text

from air_quality_platform.utility.constants import DATABASE, DB_CONNECTION_URL, POSTGRES_USER, POSTGRES_PASSWORD
from dotenv import load_dotenv

load_dotenv()

#Setting up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_config(config_path):
    """ Load configuration from YAML file."""
    with open(config_path, 'r') as file:
        return yaml.safe_load(file)

def get_db_engine(db_connection_url):
    """Create and return a SQLAlchemy database engine."""
    logger.info("Creating database engine...")

    engine = create_engine(
        db_connection_url,
        pool_pre_ping=True,
    )

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT version()"))

        logger.info("PostgreSQL connection successful!")

        return engine

    except Exception:
        engine.dispose()
        logger.exception("PostgreSQL connection failed.")
        raise   

def get_db_connection(config):
    """Build the database connection URL from configuration and environment variables."""
    db_username = os.getenv(POSTGRES_USER)
    db_password = os.getenv(POSTGRES_PASSWORD)
    db_host = os.getenv("POSTGRES_HOST", "localhost")


    if not db_username or not db_password:
        raise ValueError("Database credentials are missing from environment variables.")

    db_connection_url_template = config[DATABASE][DB_CONNECTION_URL]

    db_connection_url = db_connection_url_template.format(
        username=db_username,
        password=db_password,
        host=db_host
    )

    return db_connection_url

def upsert_dataframe(df, engine, schema_name, table_name, key_columns):
    """Load a DataFrame via a staging table; on key conflict, update the existing row."""
    staging = f"{table_name}_staging"
    df.to_sql(staging, engine, if_exists="replace", index=False, schema=schema_name)

    columns = ", ".join(df.columns)
    keys = ", ".join(key_columns)
    value_columns = [c for c in df.columns if c not in key_columns]

    if value_columns:
        updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in value_columns)
        on_conflict = f"DO UPDATE SET {updates}"
    else:
        on_conflict = "DO NOTHING"

    insert_sql = text(f"""
        INSERT INTO {schema_name}.{table_name} ({columns})
        SELECT {columns} FROM {schema_name}.{staging}
        ON CONFLICT ({keys}) {on_conflict}
    """)

    with engine.begin() as conn:
        conn.execute(insert_sql)
        conn.execute(text(f"DROP TABLE {schema_name}.{staging}"))

    logger.info(f"Upserted {len(df)} rows into {schema_name}.{table_name}")

def run_sql_script(engine, script_path):
    """ Execute a .sql file in a single transaction. """
    sql = Path(script_path).read_text()

    with engine.begin() as conn:
        conn.exec_driver_sql(sql)
        logger.info(f"Executed SQL script: {script_path}")
