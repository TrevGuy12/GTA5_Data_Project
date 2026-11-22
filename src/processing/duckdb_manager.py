"""DuckDB Analytics Manager for GTA 5 Review Project.

Handles initialization of local DuckDB tables, schema setup,
normalization transformations, and time-series aggregation views.
"""

from pathlib import Path
from typing import Optional
import duckdb
from config import DUCKDB_PATH


class DuckDBManager:
    """Manages the local DuckDB analytical database."""

    def __init__(self, db_path: Path = DUCKDB_PATH):
        self.db_path = db_path

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Create or connect to the local DuckDB database."""
        return duckdb.connect(str(self.db_path))

    def init_schema(self):
        """Creates the tables and views required for review analytics."""
        con = self.get_connection()
        try:
            # 1. Raw Steam Player Reviews Table
            con.execute("""
                CREATE TABLE IF NOT EXISTS raw_steam_reviews (
                    review_id VARCHAR PRIMARY KEY,
                    voted_up BOOLEAN,
                    playtime_at_review_hours DOUBLE,
                    timestamp_created BIGINT,
                    review_date DATE,
                    votes_helpful INTEGER,
                    weighted_vote_score DOUBLE,
                    steam_purchase BOOLEAN
                );
            """)

            # 2. Raw Critic Reviews Table
            con.execute("""
                CREATE TABLE IF NOT EXISTS raw_critic_reviews (
                    review_id VARCHAR PRIMARY KEY,
                    outlet_name VARCHAR,
                    critic_name VARCHAR,
                    score_raw VARCHAR,
                    score_normalized DOUBLE,
                    review_date DATE,
                    platform VARCHAR,
                    url VARCHAR
                );
            """)

            # 3. Aggregated Timeline Table / View for Web & Visualization
            con.execute("""
                CREATE TABLE IF NOT EXISTS aggregated_rating_timeline (
                    time_period VARCHAR PRIMARY KEY,
                    year INTEGER,
                    month INTEGER,
                    player_review_count INTEGER,
                    player_positive_pct DOUBLE,
                    player_rolling_avg_pct DOUBLE,
                    critic_review_count INTEGER,
                    critic_avg_score DOUBLE,
                    notable_event VARCHAR
                );
            """)

            print(f"[DuckDB] Schemas initialized successfully at: {self.db_path}")
        finally:
            con.close()


if __name__ == "__main__":
    manager = DuckDBManager()
    manager.init_schema()
