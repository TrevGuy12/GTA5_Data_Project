# %% [markdown]
# # GTA 5 Data Sanity & Integrity Check Sandbox (Pure Python / Pandas)
# 
# Use this notebook to inspect raw and processed review data, verify score distributions,
# detect corrupted rows, and sanity check DataFrames before exporting to PostgreSQL.

# %%
import sys
from pathlib import Path

# Add project root to path so we can import config & utilities
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import numpy as np
from config import (
    CLEAN_STEAM_FILE,
    CLEAN_CRITIC_FILE,
    AGGREGATED_TIMELINE_CSV,
    RAW_DATA_DIR,
)
from src.processing.pipeline import ReviewDataPipeline

print(f"Data directory: {RAW_DATA_DIR.parent}")
pipeline = ReviewDataPipeline()

# %% [markdown]
# ## 1. Load Raw Review Data via Pipeline
# Read raw JSON files from `data/raw/` and convert them directly to Pandas DataFrames.

# %%
raw_steam_df = pipeline.load_raw_steam_reviews()
raw_critic_df = pipeline.load_raw_critic_reviews()

print(f"Loaded Raw Steam Reviews: {len(raw_steam_df):,} records")
print(f"Loaded Raw Critic Reviews: {len(raw_critic_df):,} records")

# %% [markdown]
# ## 2. Data Cleaning & Normalization Checks
# Clean the records and verify that normalized critic scores stay strictly within 0.0 – 100.0.

# %%
clean_steam_df = pipeline.clean_steam_data(raw_steam_df)
clean_critic_df = pipeline.clean_critic_data(raw_critic_df)

if not clean_critic_df.empty:
    critic_anomalies = clean_critic_df[
        (clean_critic_df["score_normalized"] < 0) | (clean_critic_df["score_normalized"] > 100)
    ]
    print(f"Critic scores outside 0–100 range: {len(critic_anomalies)}")

if not clean_steam_df.empty:
    # Check for invalid dates (before GTA V initial Sept 2013 launch)
    invalid_dates = clean_steam_df[
        pd.to_datetime(clean_steam_df["review_date"]) < pd.to_datetime("2013-09-01")
    ]
    print(f"Steam reviews with pre-release dates: {len(invalid_dates)}")

# %% [markdown]
# ## 3. Inspect Summary Statistics
# View distributions, playtime percentiles, and missing value counts.

# %%
if not clean_steam_df.empty:
    print("--- Steam Player Review Stats ---")
    print(clean_steam_df[["playtime_at_review_hours", "votes_helpful"]].describe())
    print("\nMissing Values:")
    print(clean_steam_df.isna().sum())

if not clean_critic_df.empty:
    print("\n--- Critic Review Stats ---")
    print(clean_critic_df[["score_normalized"]].describe())
    print("\nMissing Values:")
    print(clean_critic_df.isna().sum())

# %% [markdown]
# ## 4. Sample Spot-Check
# Inspect a random sample of rows directly in Python.

# %%
if not clean_steam_df.empty:
    print("--- Sample Steam Reviews ---")
    print(clean_steam_df.head(5)[["review_id", "voted_up", "playtime_at_review_hours", "review_date"]])

if not clean_critic_df.empty:
    print("--- Sample Critic Reviews ---")
    print(clean_critic_df.head(5)[["outlet_name", "score_raw", "score_normalized", "review_date", "platform"]])
