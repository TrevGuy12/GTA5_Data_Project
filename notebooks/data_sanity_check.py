# %% [markdown]
# # GTA 5 Data Sanity, Integrity & Trend Visualization Notebook
# 
# Use this notebook to inspect raw and processed review data, verify score distributions,
# detect corrupted rows, and visualize monthly trends and playtime distributions.

# %%
import sys
from pathlib import Path

# Add project root to path so we can import config & utilities
PROJECT_ROOT = Path(__file__).resolve().parent.parent if "__file__" in locals() else Path("..").resolve()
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
# ## 1. Load Processed Clean Data
# Read the cleaned Parquet file directly from `data/processed/`.
# If it doesn't exist yet, the pipeline processes the raw data.

# %%
if CLEAN_STEAM_FILE.exists():
    print(f"Loading cleaned data from: {CLEAN_STEAM_FILE.name}")
    df = pd.read_parquet(CLEAN_STEAM_FILE)
else:
    print("Processed file not found. Running cleaning pipeline on raw data...")
    df = pipeline.run_steam_pipeline()

print(f"Total Clean Records: {len(df):,}")
print(f"Date Range: {df['review_date'].min()} to {df['review_date'].max()}")
df.head(3)

# %% [markdown]
# ## 2. Summary Statistics & Sentiment Overview
# Check overall positive recommendation rate and playtime distribution.

# %%
total_reviews = len(df)
positive_count = df["voted_up"].sum()
negative_count = total_reviews - positive_count
approval_rate = (positive_count / total_reviews) * 100

print(f"=== OVERALL SENTIMENT ===")
print(f"Total Clean Reviews: {total_reviews:,}")
print(f"Positive (Recommended):     {positive_count:,} ({approval_rate:.1f}%)")
print(f"Negative (Not Recommended): {negative_count:,} ({100 - approval_rate:.1f}%)")
print("\n=== PLAYTIME STATS (HOURS AT REVIEW) ===")
print(df["playtime_at_review_hours"].describe())

# %% [markdown]
# ## 3. Monthly Sentiment Trend & Volume Table
# Aggregate reviews by month to calculate approval percentage and volume.

# %%
df["review_date"] = pd.to_datetime(df["review_date"])
df["year_month"] = df["review_date"].dt.to_period("M").astype(str)

monthly = df.groupby("year_month").agg(
    total_reviews=("review_id", "count"),
    positive_reviews=("voted_up", "sum"),
    avg_playtime_hours=("playtime_at_review_hours", "mean")
).reset_index()

monthly["negative_reviews"] = monthly["total_reviews"] - monthly["positive_reviews"]
monthly["approval_pct"] = (monthly["positive_reviews"] / monthly["total_reviews"]) * 100
monthly["avg_playtime_hours"] = monthly["avg_playtime_hours"].round(1)
monthly["approval_pct"] = monthly["approval_pct"].round(1)

print("\n--- MONTHLY SENTIMENT BREAKDOWN ---")
print(monthly.to_string(index=False))

# %% [markdown]
# ## 4. In-Terminal / Notebook Visual Graph: Monthly Trend
# Horizontal bar visualizer for monthly approval % and review volume.

# %%
print("=" * 70)
print("GTA 5 MONTHLY PLAYER APPROVAL RATE (%) OVER TIME")
print("=" * 70)
for _, row in monthly.iterrows():
    pct = row["approval_pct"]
    bar_len = int(pct / 2.5)  # 100% -> 40 chars
    bar = "█" * bar_len + "░" * (40 - bar_len)
    
    # Highlight anomaly (July dip)
    flag = " ⚠️ DIP" if pct < 30 else ""
    print(f"{row['year_month']} | {bar} | {pct:5.1f}% ({row['total_reviews']:3d} reviews){flag}")
print("=" * 70)

# %% [markdown]
# ## 5. Playtime vs. Sentiment Analysis
# Does player satisfaction decrease as total playtime in Los Santos increases?

# %%
bins = [0, 10, 50, 100, 500, 100000]
labels = ["< 10 hrs (New)", "10-50 hrs", "50-100 hrs", "100-500 hrs", "500+ hrs (Veterans)"]
df["playtime_bracket"] = pd.cut(df["playtime_at_review_hours"], bins=bins, labels=labels)

bracket_stats = df.groupby("playtime_bracket", observed=False).agg(
    review_count=("review_id", "count"),
    positive_count=("voted_up", "sum"),
).reset_index()

bracket_stats["approval_pct"] = ((bracket_stats["positive_count"] / bracket_stats["review_count"]) * 100).round(1)

print("\n" + "=" * 70)
print("PLAYER APPROVAL BY PLAYTIME AT REVIEW")
print("=" * 70)
for _, row in bracket_stats.iterrows():
    pct = row["approval_pct"]
    bar_len = int(pct / 2.5)
    bar = "█" * bar_len + "░" * (40 - bar_len)
    print(f"{row['playtime_bracket']:20s} | {bar} | {pct:5.1f}% ({row['review_count']:3d} reviews)")
print("=" * 70)

# %% [markdown]
# ## 6. Inspect Sample Reviews (After Emoji Stripping)

# %%
print("\n--- SAMPLE CLEANED REVIEWS ---")
for i, row in df.sample(min(5, len(df)), random_state=42).iterrows():
    status = "👍 RECOMMENDED" if row["voted_up"] else "👎 NOT RECOMMENDED"
    print(f"\n[{status}] Playtime: {row['playtime_at_review_hours']:.1f} hrs | Date: {row['review_date'].strftime('%Y-%m-%d')}")
    print(f"Review: {row['review_text'][:120]}...")
