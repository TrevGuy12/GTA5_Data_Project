"""Bridge module to export aggregated data from DuckDB to PostgreSQL.

Serves the website frontend by publishing the clean, aggregated rating
timeline into a PostgreSQL database with proper web indexing.
"""

from typing import Optional
import duckdb
import pandas as pd
from sqlalchemy import create_engine, text
from config import DUCKDB_PATH, get_postgres_uri


def init_postgres_schema(engine=None):
    """Initializes tables and indexes inside PostgreSQL for web serving."""
    if engine is None:
        engine = create_engine(get_postgres_uri())

    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS aggregated_rating_timeline (
                time_period VARCHAR(7) PRIMARY KEY, -- e.g. '2015-04'
                year INT NOT NULL,
                month INT NOT NULL,
                player_review_count INT NOT NULL DEFAULT 0,
                player_positive_pct NUMERIC(5, 2),
                player_rolling_avg_pct NUMERIC(5, 2),
                critic_review_count INT NOT NULL DEFAULT 0,
                critic_avg_score NUMERIC(5, 2),
                notable_event VARCHAR(255)
            );

            CREATE INDEX IF NOT EXISTS idx_timeline_period ON aggregated_rating_timeline(time_period);
            CREATE INDEX IF NOT EXISTS idx_timeline_dates ON aggregated_rating_timeline(year, month);
        """))
    print("[PostgreSQL] Tables & indexes initialized successfully.")


def export_aggregated_to_postgres(duckdb_path=DUCKDB_PATH, engine=None):
    """Reads the aggregated timeline from DuckDB and updates PostgreSQL."""
    if engine is None:
        engine = create_engine(get_postgres_uri())

    # Read from DuckDB
    con = duckdb.connect(str(duckdb_path))
    try:
        df = con.execute("SELECT * FROM aggregated_rating_timeline ORDER BY time_period ASC").fetchdf()
    finally:
        con.close()

    if df.empty:
        print("[Export] No records found in DuckDB aggregated_rating_timeline. Nothing to export yet.")
        return

    # Write to PostgreSQL
    init_postgres_schema(engine)
    df.to_sql("aggregated_rating_timeline", engine, if_exists="replace", index=False)
    print(f"[Export] Successfully synced {len(df)} monthly aggregate rows to PostgreSQL.")


if __name__ == "__main__":
    print(f"[Export] Target PostgreSQL URI: {get_postgres_uri()}")
