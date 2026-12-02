import logging
from pathlib import Path

from air_quality_platform.utility.utils import run_sql_script

logger = logging.getLogger(__name__)

GOLD_SCRIPTS = ["air_quality_daily.sql","air_quality_monthly.sql","city_comparison.sql"]

def build_gold(engine, sql_dir):
    """Build every Gold table from Silver (DROP + CREATE, so it is idempotent)."""
    for script in GOLD_SCRIPTS:
        run_sql_script(engine, Path(sql_dir)/ "gold" / script)

    logger.info("Gold layer built successfully.")

