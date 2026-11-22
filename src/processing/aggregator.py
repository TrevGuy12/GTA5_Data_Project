"""Time-series aggregation pipeline.

Groups individual reviews into time buckets (e.g., monthly) and calculates:
- Player sentiment (% positive, total volume)
- Critic scores (average score, total volume)
- Rolling averages to smooth out short-term fluctuations
"""

import pandas as pd


def aggregate_monthly(steam_df: pd.DataFrame, critic_df: pd.DataFrame) -> pd.DataFrame:
    """Combines player and critic datasets into a unified monthly time-series dataframe."""
    # Skeleton placeholder - to be implemented during data processing stage
    return pd.DataFrame()
