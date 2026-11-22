# %% [markdown]
# # GTA 5 Data Sanity & Integrity Check Sandbox
# 
# Use this notebook to inspect DuckDB data, verify score distributions,
# detect corrupted rows, and sanity check tables before exporting to PostgreSQL.

# %%
import sys
from pathlib import Path

# Add project root to path so we can import config & utilities
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import duckdb
import pandas as pd
from config import DUCKDB_PATH

print(f"Connecting to DuckDB at: {DUCKDB_PATH}")
con = duckdb.connect(str(DUCKDB_PATH), read_only=True)

# %% [markdown]
# ## 1. Row Counts & Table Status
# Check how many rows exist in each table.

# %%
tables = con.execute("SHOW TABLES").fetchall()
print("Available Tables:", tables)

for (table_name,) in tables:
    count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    print(f" - {table_name}: {count:,} records")

# %% [markdown]
# ## 2. Data Integrity Checks
# Verify score ranges, missing values, and date boundaries.

# %%
# Check Critic score ranges (must be 0.0 - 100.0)
critic_anomalies = con.execute("""
    SELECT COUNT(*) 
    FROM raw_critic_reviews 
    WHERE score_normalized < 0 OR score_normalized > 100
""").fetchone()[0]
print(f"Critic scores outside 0-100 range: {critic_anomalies}")

# Check for unexpected dates (before GTA V launch in Sept 2013 or future dates)
date_anomalies = con.execute("""
    SELECT COUNT(*) 
    FROM raw_steam_reviews 
    WHERE review_date < '2013-09-01' OR review_date > CURRENT_DATE
""").fetchone()[0]
print(f"Steam reviews with invalid dates: {date_anomalies}")

# %% [markdown]
# ## 3. Sample Spot-Check
# Look at random records to make sure fields look clean.

# %%
print("--- Sample Critic Reviews ---")
display_critic = con.execute("SELECT * FROM raw_critic_reviews LIMIT 5").fetchdf()
print(display_critic)

print("\n--- Sample Steam Reviews ---")
display_steam = con.execute("SELECT * FROM raw_steam_reviews LIMIT 5").fetchdf()
print(display_steam)

# %% [markdown]
# ## 4. Aggregated Timeline Preview
# Preview monthly player approval percentages alongside critic scores.

# %%
timeline_df = con.execute("""
    SELECT time_period, player_review_count, player_positive_pct, critic_avg_score, notable_event
    FROM aggregated_rating_timeline
    ORDER BY time_period ASC
    LIMIT 12
""").fetchdf()

print("--- Aggregated Timeline Preview ---")
print(timeline_df)

# %%
# Close connection when finished
con.close()
