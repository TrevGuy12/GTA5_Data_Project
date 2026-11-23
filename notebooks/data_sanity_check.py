# %% [markdown]
# # GTA 5 Data Sanity, Integrity & Trend Visualization Notebook
# 
# Use this notebook to inspect raw and processed review data, verify score distributions,
# detect corrupted rows, and visualize monthly trends and playtime distributions.
# Compares 562k+ Steam Player Reviews against 141 OpenCritic Professional Critic Reviews.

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
from src.visualization.plot_trends import generate_comparison_plot

print(f"Project directory: {PROJECT_ROOT}")
pipeline = ReviewDataPipeline()

# %% [markdown]
# ## 1. Load Processed Clean Steam Player Data
# Read the cleaned Parquet file directly from `data/processed/clean_steam_reviews.parquet`.

# %%
if CLEAN_STEAM_FILE.exists():
    print(f"Loading cleaned Steam data from: {CLEAN_STEAM_FILE.name}")
    df_steam = pd.read_parquet(CLEAN_STEAM_FILE)
else:
    print("Processed Steam file not found. Running cleaning pipeline on raw data...")
    df_steam = pipeline.run_steam_pipeline()

print(f"Total Clean Steam Reviews: {len(df_steam):,}")
print(f"Date Range: {df_steam['review_date'].min()} to {df_steam['review_date'].max()}")
df_steam.head(3)

# %% [markdown]
# ## 2. Steam Player Sentiment Overview
# Check overall positive recommendation rate and playtime distribution.

# %%
total_player_reviews = len(df_steam)
positive_count = df_steam["voted_up"].sum()
negative_count = total_player_reviews - positive_count
approval_rate = (positive_count / total_player_reviews) * 100

print(f"=== STEAM PLAYER SENTIMENT ===")
print(f"Total Clean Reviews: {total_player_reviews:,}")
print(f"Positive (Recommended):     {positive_count:,} ({approval_rate:.1f}%)")
print(f"Negative (Not Recommended): {negative_count:,} ({100 - approval_rate:.1f}%)")
print("\n=== PLAYTIME STATS (HOURS AT REVIEW) ===")
print(df_steam["playtime_at_review_hours"].describe())

# %% [markdown]
# ## 3. Playtime vs. Sentiment Analysis
# Does player satisfaction decrease as total playtime in Los Santos increases?

# %%
bins = [0, 10, 50, 100, 500, 100000]
labels = ["< 10 hrs (New)", "10-50 hrs", "50-100 hrs", "100-500 hrs", "500+ hrs (Veterans)"]
df_steam["playtime_bracket"] = pd.cut(df_steam["playtime_at_review_hours"], bins=bins, labels=labels)

bracket_stats = df_steam.groupby("playtime_bracket", observed=False).agg(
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
    print(f"{row['playtime_bracket']:20s} | {bar} | {pct:5.1f}% ({row['review_count']:,} reviews)")
print("=" * 70)

# %% [markdown]
# ## 4. Load Processed Clean OpenCritic Reviews
# Read cleaned professional critic reviews from `data/processed/clean_critic_reviews.parquet`.

# %%
if CLEAN_CRITIC_FILE.exists():
    print(f"Loading cleaned Critic data from: {CLEAN_CRITIC_FILE.name}")
    df_critic = pd.read_parquet(CLEAN_CRITIC_FILE)
else:
    print("Processed Critic file not found. Running cleaning pipeline on raw critic data...")
    df_critic = pipeline.run_critic_pipeline()

print(f"Total Critic Reviews: {len(df_critic)}")
print(f"Scored Critic Reviews: {df_critic['score_normalized'].notna().sum()}")
print(f"Date Range: {df_critic['review_date'].min()} to {df_critic['review_date'].max()}")
print("\n=== CRITIC SCORE SUMMARY (0–100 SCALE) ===")
print(df_critic["score_normalized"].describe())

# %% [markdown]
# ## 5. Top Critic Outlets & Sample Reviews
# Inspect high-profile publications and cleaned snippet texts.

# %%
print("\n=== TOP OUTLETS BY REVIEW COUNT ===")
print(df_critic["outlet_name"].value_counts().head(10))

print("\n=== SAMPLE CLEANED CRITIC REVIEWS ===")
sample_critics = df_critic.dropna(subset=["score_normalized"]).sample(min(5, len(df_critic)), random_state=42)
for _, row in sample_critics.iterrows():
    print(f"[{row['outlet_name']}] {row['critic_name']} | Score: {row['score_normalized']:.0f}/100 | Date: {row['review_date']} | Platform: {row['platform']}")
    if row['review_snippet']:
        print(f"  Snippet: \"{row['review_snippet'][:140]}\"")
    print()

# %% [markdown]
# ## 6. Unified Monthly Timeline: Critics vs. Players
# Load `aggregated_rating_timeline.csv` and inspect milestone comparison periods.

# %%
if AGGREGATED_TIMELINE_CSV.exists():
    df_timeline = pd.read_csv(AGGREGATED_TIMELINE_CSV)
else:
    df_timeline = pipeline.run_aggregation_pipeline(steam_df=df_steam, critic_df=df_critic)

print(f"Total Monthly Periods: {len(df_timeline)}")
print(f"Timeline Range: {df_timeline['year_month'].min()} to {df_timeline['year_month'].max()}")

print("\n=== KEY MILESTONE COMPARISON TABLE ===")
has_event = df_timeline["notable_event"].fillna("").str.strip() != ""
milestones = df_timeline[has_event][
    [
        "year_month",
        "notable_event",
        "player_reviews_count",
        "player_positive_pct",
        "player_rolling_pct",
        "critic_reviews_count",
        "critic_avg_score",
        "critic_cumulative_avg",
    ]
]
print(milestones.to_string(index=False))

# %% [markdown]
# ## 7. Interactive Timeline Plot
# Generate and open the interactive Plotly dual-axis visualization.

# %%
plot_file = generate_comparison_plot(df_timeline)
print(f"\nInteractive visualization available at: {plot_file}")
