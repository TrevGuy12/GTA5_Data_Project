"""Time-series aggregation pipeline.

Groups individual reviews into monthly time buckets and calculates:
- Player sentiment (% positive, total volume, average playtime)
- Critic scores (average score, volume, cumulative critic score)
- Rolling averages to smooth out short-term fluctuations
- Notable milestone events across GTA V history
"""

from typing import Optional
import numpy as np
import pandas as pd

# Historical milestone events mapped to YYYY-MM
GTA5_NOTABLE_EVENTS = {
    "2013-09": "Original Release (PS3 & Xbox 360)",
    "2014-11": "Next-Gen Console Launch (PS4 & Xbox One)",
    "2015-04": "PC Release on Steam (Launch & Online Heists)",
    "2015-12": "Executives and Other Criminals Update",
    "2016-06": "Further Adventures in Finance and Felony",
    "2016-10": "Bikers Update",
    "2017-06": "Take-Two OpenIV Cease & Desist (Review Bomb)",
    "2017-12": "The Doomsday Heist Update",
    "2018-07": "After Hours (Nightclubs) Update",
    "2019-07": "The Diamond Casino & Resort Update",
    "2019-12": "The Diamond Casino Heist",
    "2020-05": "Epic Games Store Free Week (Player Surge)",
    "2020-12": "The Cayo Perico Heist Update",
    "2021-12": "The Contract (Franklin & Dr. Dre) Update",
    "2022-03": "PS5 & Xbox Series X/S Expanded Edition",
    "2022-07": "The Criminal Enterprises Update",
    "2023-12": "GTA VI Official Reveal Trailer",
}


def aggregate_monthly(
    steam_df: Optional[pd.DataFrame] = None,
    critic_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Combines player and critic datasets into a unified monthly time-series dataframe.
    
    Args:
        steam_df: Cleaned Steam player reviews dataframe.
        critic_df: Cleaned OpenCritic reviews dataframe.
        
    Returns:
        Unified DataFrame with monthly player sentiment, critic scores, and historical events.
    """
    has_steam = steam_df is not None and not steam_df.empty
    has_critic = critic_df is not None and not critic_df.empty

    if not has_steam and not has_critic:
        return pd.DataFrame()

    player_monthly = pd.DataFrame()
    critic_monthly = pd.DataFrame()

    # 1. Aggregate Steam Player Reviews by Month
    if has_steam:
        sdf = steam_df.copy()
        if "year_month" not in sdf.columns:
            sdf["year_month"] = pd.to_datetime(sdf["review_date"]).dt.to_period("M").astype(str)

        # Aggregate metrics
        player_monthly = (
            sdf.groupby("year_month")
            .agg(
                player_reviews_count=("review_id", "count"),
                player_positive_count=("voted_up", "sum"),
                player_avg_playtime_hours=("playtime_at_review_hours", "mean"),
            )
            .reset_index()
        )
        player_monthly["player_positive_pct"] = (
            (player_monthly["player_positive_count"] / player_monthly["player_reviews_count"]) * 100.0
        ).round(1)
        player_monthly["player_avg_playtime_hours"] = player_monthly["player_avg_playtime_hours"].round(1)

    # 2. Aggregate OpenCritic Critic Reviews by Month
    if has_critic:
        cdf = critic_df.copy()
        if "year_month" not in cdf.columns:
            cdf["year_month"] = pd.to_datetime(cdf["review_date"]).dt.to_period("M").astype(str)

        critic_monthly = (
            cdf.groupby("year_month")
            .agg(
                critic_reviews_count=("review_id", "count"),
                critic_avg_score=("score_normalized", "mean"),
            )
            .reset_index()
        )
        critic_monthly["critic_avg_score"] = critic_monthly["critic_avg_score"].round(1)

    # 3. Create Continuous Monthly Timeline Range
    min_date = "2013-09"
    max_date = "2026-11"

    if has_steam:
        min_date = min(min_date, player_monthly["year_month"].min())
        max_date = max(max_date, player_monthly["year_month"].max())
    if has_critic:
        min_date = min(min_date, critic_monthly["year_month"].min())
        max_date = max(max_date, critic_monthly["year_month"].max())

    periods = pd.period_range(start=min_date, end=max_date, freq="M")
    timeline_df = pd.DataFrame({"year_month": periods.astype(str)})

    # 4. Merge Player and Critic Aggregations
    if not player_monthly.empty:
        timeline_df = pd.merge(timeline_df, player_monthly, on="year_month", how="left")
    else:
        timeline_df["player_reviews_count"] = 0
        timeline_df["player_positive_count"] = 0
        timeline_df["player_positive_pct"] = np.nan
        timeline_df["player_avg_playtime_hours"] = np.nan

    if not critic_monthly.empty:
        timeline_df = pd.merge(timeline_df, critic_monthly, on="year_month", how="left")
    else:
        timeline_df["critic_reviews_count"] = 0
        timeline_df["critic_avg_score"] = np.nan

    # Fill review counts with 0 where there were no reviews
    timeline_df["player_reviews_count"] = timeline_df["player_reviews_count"].fillna(0).astype(int)
    timeline_df["player_positive_count"] = timeline_df["player_positive_count"].fillna(0).astype(int)
    timeline_df["critic_reviews_count"] = timeline_df["critic_reviews_count"].fillna(0).astype(int)

    # 5. Compute Rolling & Cumulative Averages
    # 3-month rolling player positive %
    timeline_df["player_rolling_pct"] = (
        timeline_df["player_positive_pct"].rolling(window=3, min_periods=1).mean().round(1)
    )

    # Cumulative critic average score (forward filled representation of critic consensus)
    timeline_df["critic_cumulative_avg"] = (
        timeline_df["critic_avg_score"]
        .expanding(min_periods=1)
        .mean()
        .round(1)
    )
    # Forward fill cumulative critic avg for display continuity
    timeline_df["critic_cumulative_avg"] = timeline_df["critic_cumulative_avg"].ffill().round(1)

    # 6. Annotate Notable Milestone Events
    timeline_df["notable_event"] = timeline_df["year_month"].map(GTA5_NOTABLE_EVENTS).fillna("")

    print(
        f"[Aggregator] Successfully aggregated {len(timeline_df)} monthly periods "
        f"({timeline_df['year_month'].min()} to {timeline_df['year_month'].max()})."
    )
    return timeline_df
