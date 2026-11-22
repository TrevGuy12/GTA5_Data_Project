"""Bridge module to export aggregated data from Pandas to PostgreSQL.

Serves the website frontend by publishing the clean, aggregated rating
timeline directly from a Pandas DataFrame into a PostgreSQL database.
"""

from typing import Optional
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
from config import AGGREGATED_TIMELINE_CSV, get_postgres_uri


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


def export_dataframe_to_postgres(df: Optional[pd.DataFrame] = None, csv_path: Path = AGGREGATED_TIMELINE_CSV, engine=None):
    """Writes an aggregated DataFrame directly to PostgreSQL.
    
    If no DataFrame is provided, attempts to load from the processed CSV.
    """
    if engine is None:
        engine = create_engine(get_postgres_uri())

    if df is None or df.empty:
        if csv_path.exists():
            print(f"[Export] Loading timeline from {csv_path.name}...")
            df = pd.read_csv(csv_path)
        else:
            print("[Export] No DataFrame provided and no processed timeline CSV found.")
            return

    if df.empty:
        print("[Export] DataFrame is empty. Nothing to export.")
        return

    # Write to PostgreSQL
    init_postgres_schema(engine)
    df.to_sql("aggregated_rating_timeline", engine, if_exists="replace", index=False)
    print(f"[Export] Successfully synced {len(df)} monthly aggregate rows to PostgreSQL.")


if __name__ == "__main__":
    print(f"[Export] Target PostgreSQL URI: {get_postgres_uri()}")
