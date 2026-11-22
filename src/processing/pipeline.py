"""Data Processing Pipeline for GTA 5 Review Project.

Handles loading raw API dumps (JSON / CSV), cleaning, normalizing,
and outputting processed datasets into Pandas DataFrames and local Parquet/CSV files.
"""

from pathlib import Path
from typing import Optional, Union
import json
import pandas as pd

from config import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    CLEAN_STEAM_FILE,
    CLEAN_CRITIC_FILE,
    AGGREGATED_TIMELINE_CSV,
)
from src.processing.normalizer import normalize_critic_score, format_review_date
from src.processing.aggregator import aggregate_monthly


class ReviewDataPipeline:
    """Pure Python / Pandas pipeline for processing GTA 5 reviews."""

    def __init__(self, raw_dir: Path = RAW_DATA_DIR, processed_dir: Path = PROCESSED_DATA_DIR):
        self.raw_dir = raw_dir
        self.processed_dir = processed_dir
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def load_raw_steam_reviews(self) -> pd.DataFrame:
        """Loads and consolidates raw Steam review data from JSONL and JSON files."""
        records = []
        jsonl_file = self.raw_dir / "steam_reviews.jsonl"
        
        # 1. Read primary streaming JSONL storage
        if jsonl_file.exists():
            try:
                with open(jsonl_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            records.append(json.loads(line))
                print(f"[Pipeline] Loaded {len(records):,} records from {jsonl_file.name}")
            except Exception as e:
                print(f"[Pipeline] Error reading {jsonl_file.name}: {e}")

        # 2. Check for any legacy or batch JSON files
        for file in self.raw_dir.glob("steam_reviews_*.json"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    reviews = data.get("reviews", [])
                    records.extend(reviews)
            except Exception as e:
                print(f"[Pipeline] Warning: Failed to read {file.name}: {e}")

        if not records:
            return pd.DataFrame()
        return pd.DataFrame(records)

    def load_raw_critic_reviews(self) -> pd.DataFrame:
        """Loads and consolidates all raw OpenCritic review JSON files."""
        records = []
        for file in self.raw_dir.glob("opencritic_reviews_*.json"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        records.extend(data)
                    elif isinstance(data, dict):
                        records.extend(data.get("reviews", []))
            except Exception as e:
                print(f"[Pipeline] Warning: Failed to read {file.name}: {e}")

        if not records:
            return pd.DataFrame()
        return pd.DataFrame(records)

    def clean_steam_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cleans raw Steam review records and formats dates."""
        if df.empty:
            return df

        clean_df = pd.DataFrame()
        clean_df["review_id"] = df["recommendationid"].astype(str)
        clean_df["voted_up"] = df["voted_up"].astype(bool)

        # Extract playtime in hours if author object exists
        if "author" in df.columns and isinstance(df["author"].iloc[0], dict):
            clean_df["playtime_at_review_hours"] = df["author"].apply(
                lambda x: round(x.get("playtime_at_review", 0) / 60.0, 1) if isinstance(x, dict) else 0.0
            )
        else:
            clean_df["playtime_at_review_hours"] = df.get("playtime_at_review_hours", 0.0)

        clean_df["timestamp_created"] = df["timestamp_created"].astype("int64")
        clean_df["review_date"] = pd.to_datetime(clean_df["timestamp_created"], unit="s").dt.date
        clean_df["votes_helpful"] = df.get("votes_up", 0)
        clean_df["weighted_vote_score"] = df.get("weighted_vote_score", 0.0)
        clean_df["steam_purchase"] = df.get("steam_purchase", True)

        # Deduplicate
        clean_df = clean_df.drop_duplicates(subset=["review_id"])
        return clean_df

    def clean_critic_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cleans raw OpenCritic review records and normalizes scores to 0-100."""
        if df.empty:
            return df

        clean_df = pd.DataFrame()
        clean_df["review_id"] = df.get("_id", df.index).astype(str)
        clean_df["outlet_name"] = df.get("Outlet", {}).apply(
            lambda x: x.get("name", "Unknown") if isinstance(x, dict) else "Unknown"
        ) if "Outlet" in df.columns else df.get("outlet_name", "Unknown")

        clean_df["critic_name"] = df.get("Authors", {}).apply(
            lambda x: x[0].get("name", "Staff") if isinstance(x, list) and len(x) > 0 and isinstance(x[0], dict) else "Staff"
        ) if "Authors" in df.columns else df.get("critic_name", "Staff")

        clean_df["score_raw"] = df.get("score", "").astype(str)
        clean_df["score_normalized"] = clean_df["score_raw"].apply(normalize_critic_score)
        clean_df["review_date"] = pd.to_datetime(df.get("publishedDate", df.get("review_date", None))).dt.date
        clean_df["platform"] = df.get("platform", "Multiplatform")
        clean_df["url"] = df.get("externalUrl", "")

        # Deduplicate
        clean_df = clean_df.drop_duplicates(subset=["review_id"])
        return clean_df

    def save_processed(
        self,
        steam_df: pd.DataFrame,
        critic_df: pd.DataFrame,
        aggregated_df: Optional[pd.DataFrame] = None,
    ):
        """Saves clean dataframes to Parquet and CSV files for easy Python analysis."""
        if not steam_df.empty:
            steam_df.to_parquet(CLEAN_STEAM_FILE, index=False)
            print(f"[Pipeline] Saved {len(steam_df)} clean Steam reviews to {CLEAN_STEAM_FILE.name}")

        if not critic_df.empty:
            critic_df.to_parquet(CLEAN_CRITIC_FILE, index=False)
            print(f"[Pipeline] Saved {len(critic_df)} clean Critic reviews to {CLEAN_CRITIC_FILE.name}")

        if aggregated_df is not None and not aggregated_df.empty:
            aggregated_df.to_csv(AGGREGATED_TIMELINE_CSV, index=False)
            print(f"[Pipeline] Saved timeline aggregation ({len(aggregated_df)} periods) to {AGGREGATED_TIMELINE_CSV.name}")


if __name__ == "__main__":
    pipeline = ReviewDataPipeline()
    print("[Pipeline] ReviewDataPipeline initialized (pure Python / Pandas).")
