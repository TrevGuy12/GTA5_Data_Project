"""Data Processing Pipeline for GTA 5 Review Project.

Handles loading raw API dumps (JSON / CSV), cleaning, normalizing,
and outputting processed datasets into Pandas DataFrames and local Parquet/CSV files.
"""

import json
from pathlib import Path
import sys
from typing import Optional, Union

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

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
from src.processing.text_cleaner import strip_emojis, is_language_match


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

    def clean_steam_data(self, df: pd.DataFrame, gut_language_mismatches: bool = True) -> pd.DataFrame:
        """Cleans raw Steam review records.
        
        Transformations applied:
        - Drops Steam Deck playtime and deck flags (retains only standard PC playtime).
        - Strips all emojis, pictographs, symbols, and zero-width characters from review text.
        - Identifies and guts reviews where the content doesn't match the declared language header.
        - Filters out empty/blank reviews (e.g. reviews that were only emojis or ASCII art).
        - Formats Unix timestamps to standard YYYY-MM-DD dates.
        - Deduplicates by recommendation ID.
        """
        if df.empty:
            return df

        clean_df = pd.DataFrame()
        clean_df["review_id"] = df["recommendationid"].astype(str)
        clean_df["voted_up"] = df["voted_up"].astype(bool)

        # 1. Standard player playtime in hours (completely ignores Steam Deck playtime/flags)
        if "author" in df.columns and isinstance(df["author"].iloc[0], dict):
            clean_df["playtime_at_review_hours"] = df["author"].apply(
                lambda x: round(x.get("playtime_at_review", 0) / 60.0, 1) if isinstance(x, dict) else 0.0
            )
        else:
            clean_df["playtime_at_review_hours"] = df.get("playtime_at_review_hours", 0.0)

        # 2. Declared language header
        clean_df["language"] = df.get("language", "english").astype(str)

        # 3. Emoji removal & text cleaning
        raw_reviews = df.get("review", "").fillna("").astype(str)
        clean_df["review_text"] = raw_reviews.apply(strip_emojis)

        # 4. Language verification
        clean_df["is_valid_language"] = [
            is_language_match(text, lang)
            for text, lang in zip(clean_df["review_text"], clean_df["language"])
        ]

        # 5. Metadata & timestamps
        clean_df["timestamp_created"] = df["timestamp_created"].astype("int64")
        clean_df["review_date"] = pd.to_datetime(clean_df["timestamp_created"], unit="s").dt.date
        clean_df["votes_helpful"] = df.get("votes_up", 0)
        clean_df["weighted_vote_score"] = df.get("weighted_vote_score", 0.0)
        clean_df["steam_purchase"] = df.get("steam_purchase", True)

        initial_count = len(clean_df)

        # Deduplicate
        clean_df = clean_df.drop_duplicates(subset=["review_id"])

        # Filter out empty reviews
        clean_df = clean_df[clean_df["review_text"].str.strip() != ""]

        # 6. Gut language mismatches if requested
        if gut_language_mismatches:
            mismatch_count = len(clean_df[~clean_df["is_valid_language"]])
            clean_df = clean_df[clean_df["is_valid_language"]]
            if mismatch_count > 0:
                print(f"[Pipeline] Gutted {mismatch_count:,} reviews with mismatched language headers.")

        dropped_count = initial_count - len(clean_df)
        print(f"[Pipeline] Steam data cleaned: {len(clean_df):,} retained ({dropped_count:,} filtered/gutted).")
        return clean_df.reset_index(drop=True)

    def clean_critic_data(self, df: Union[pd.DataFrame, list]) -> pd.DataFrame:
        """Cleans raw OpenCritic review records, normalizes scores to 0-100, and strips emojis."""
        if isinstance(df, pd.DataFrame):
            if df.empty:
                return pd.DataFrame()
            records = df.to_dict(orient="records")
        elif isinstance(df, list):
            if not df:
                return pd.DataFrame()
            records = df
        else:
            return pd.DataFrame()

        clean_records = []
        for r in records:
            rev_id = str(r.get("_id") or "")
            outlet_info = r.get("Outlet") or {}
            outlet_name = outlet_info.get("name") if isinstance(outlet_info, dict) else str(r.get("outlet_name") or "Unknown")

            # Critic author: check Authors list, then alias, then fallback
            authors = r.get("Authors")
            if isinstance(authors, list) and len(authors) > 0 and isinstance(authors[0], dict) and authors[0].get("name"):
                critic_name = authors[0].get("name")
            elif r.get("alias"):
                critic_name = str(r.get("alias"))
            else:
                critic_name = "Staff"

            # Score and format normalization
            fmt_info = r.get("ScoreFormat") or {}
            fmt_name = fmt_info.get("name") if isinstance(fmt_info, dict) else None
            raw_score = r.get("score")
            norm_score = normalize_critic_score(raw_score, format_name=fmt_name)

            # Publication date
            raw_date = r.get("publishedDate") or r.get("review_date")
            clean_date = format_review_date(raw_date)
            year_month = clean_date[:7] if clean_date else None

            # Platform string
            plat_list = r.get("Platforms")
            if isinstance(plat_list, list) and len(plat_list) > 0:
                p_names = [
                    p.get("shortName") or p.get("name")
                    for p in plat_list
                    if isinstance(p, dict) and (p.get("shortName") or p.get("name"))
                ]
                platform = ", ".join(p_names) if p_names else "Multiplatform"
            else:
                platform = "Multiplatform"

            # Snippet & Title cleaned of emojis
            snip_val = r.get("snippet")
            clean_snippet = strip_emojis(str(snip_val)) if snip_val is not None and not pd.isna(snip_val) else ""
            title_val = r.get("title")
            clean_title = strip_emojis(str(title_val)) if title_val is not None and not pd.isna(title_val) else ""

            clean_records.append({
                "review_id": rev_id,
                "outlet_name": outlet_name,
                "critic_name": critic_name,
                "score_raw": str(raw_score) if raw_score is not None else "",
                "score_format": fmt_name or "",
                "score_normalized": norm_score,
                "review_date": clean_date,
                "year_month": year_month,
                "platform": platform,
                "review_snippet": clean_snippet,
                "title": clean_title,
                "url": r.get("externalUrl") or "",
                "language": r.get("language") or "en",
            })

        clean_df = pd.DataFrame(clean_records)
        clean_df = clean_df.drop_duplicates(subset=["review_id"])
        clean_df = clean_df.sort_values(by="review_date", ascending=True).reset_index(drop=True)
        print(f"[Pipeline] OpenCritic data cleaned: {len(clean_df)} reviews normalized (valid scores: {clean_df['score_normalized'].notna().sum()}).")
        return clean_df

    def save_processed(
        self,
        steam_df: Optional[pd.DataFrame] = None,
        critic_df: Optional[pd.DataFrame] = None,
        aggregated_df: Optional[pd.DataFrame] = None,
    ):
        """Saves clean dataframes to Parquet and CSV files for easy Python analysis."""
        if steam_df is not None and not steam_df.empty:
            steam_df.to_parquet(CLEAN_STEAM_FILE, index=False)
            print(f"[Pipeline] Saved {len(steam_df):,} clean Steam reviews to {CLEAN_STEAM_FILE.name}")

        if critic_df is not None and not critic_df.empty:
            critic_df.to_parquet(CLEAN_CRITIC_FILE, index=False)
            print(f"[Pipeline] Saved {len(critic_df):,} clean Critic reviews to {CLEAN_CRITIC_FILE.name}")

        if aggregated_df is not None and not aggregated_df.empty:
            aggregated_df.to_csv(AGGREGATED_TIMELINE_CSV, index=False)
            print(f"[Pipeline] Saved timeline aggregation ({len(aggregated_df)} periods) to {AGGREGATED_TIMELINE_CSV.name}")

    def run_steam_pipeline(self, gut_language_mismatches: bool = True) -> pd.DataFrame:
        """Streams and cleans raw Steam reviews line by line with minimal memory usage."""
        print("[Pipeline] Running high-performance Steam data cleaning pipeline...")
        jsonl_file = self.raw_dir / "steam_reviews.jsonl"
        if not jsonl_file.exists():
            print("[Pipeline] No raw Steam reviews found in data/raw/.")
            return pd.DataFrame()

        records = {
            "review_id": [],
            "voted_up": [],
            "playtime_at_review_hours": [],
            "language": [],
            "review_text": [],
            "timestamp_created": [],
            "review_date": [],
            "votes_helpful": [],
            "weighted_vote_score": [],
            "steam_purchase": [],
        }

        seen_ids = set()
        total_raw = 0
        gutted_mismatches = 0
        empty_gutted = 0

        with open(jsonl_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                total_raw += 1
                try:
                    r = json.loads(line)
                    rec_id = str(r.get("recommendationid", ""))
                    if not rec_id or rec_id in seen_ids:
                        continue

                    # 1. Emoji stripping & whitespace cleanup
                    raw_text = r.get("review") or ""
                    cleaned_text = strip_emojis(raw_text)
                    if not cleaned_text:
                        empty_gutted += 1
                        continue

                    # 2. Declared language header
                    lang = str(r.get("language") or "english").strip().lower()

                    # 3. Language verification (gutting mismatches)
                    if gut_language_mismatches and not is_language_match(cleaned_text, lang):
                        gutted_mismatches += 1
                        continue

                    # 4. Standard PC playtime (ignores Steam Deck playtime/flags)
                    author = r.get("author") or {}
                    playtime_mins = author.get("playtime_at_review", 0) if isinstance(author, dict) else 0
                    playtime_hrs = round(playtime_mins / 60.0, 1)

                    ts = int(r.get("timestamp_created", 0))

                    seen_ids.add(rec_id)
                    records["review_id"].append(rec_id)
                    records["voted_up"].append(bool(r.get("voted_up")))
                    records["playtime_at_review_hours"].append(playtime_hrs)
                    records["language"].append(lang)
                    records["review_text"].append(cleaned_text)
                    records["timestamp_created"].append(ts)
                    records["review_date"].append(pd.to_datetime(ts, unit="s").date())
                    records["votes_helpful"].append(int(r.get("votes_up", 0)))
                    records["weighted_vote_score"].append(float(r.get("weighted_vote_score", 0.0)))
                    records["steam_purchase"].append(bool(r.get("steam_purchase", True)))

                except Exception:
                    continue

        clean_df = pd.DataFrame(records)
        print(f"[Pipeline] Processed {total_raw:,} raw reviews.")
        print(f"[Pipeline] Gutted {gutted_mismatches:,} language mismatches and {empty_gutted:,} empty/symbol reviews.")
        print(f"[Pipeline] Cleaned dataset ready: {len(clean_df):,} unique verified reviews.")

        self.save_processed(steam_df=clean_df)
        return clean_df

    def run_critic_pipeline(self) -> pd.DataFrame:
        """Loads raw OpenCritic JSON, cleans, normalizes, and saves to Parquet."""
        print("[Pipeline] Running OpenCritic cleaning pipeline...")
        raw_critic_df = self.load_raw_critic_reviews()
        if raw_critic_df.empty:
            print("[Pipeline] No raw critic reviews found in data/raw/.")
            return pd.DataFrame()

        clean_critic_df = self.clean_critic_data(raw_critic_df)
        self.save_processed(critic_df=clean_critic_df)
        return clean_critic_df

    def run_aggregation_pipeline(
        self,
        steam_df: Optional[pd.DataFrame] = None,
        critic_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """Aggregates Steam and Critic datasets into a unified timeline and saves CSV."""
        print("[Pipeline] Generating unified Player vs. Critic timeline aggregation...")
        if steam_df is None and CLEAN_STEAM_FILE.exists():
            print(f"[Pipeline] Loading existing clean Steam reviews from {CLEAN_STEAM_FILE.name}...")
            steam_df = pd.read_parquet(CLEAN_STEAM_FILE)
        elif steam_df is None:
            steam_df = self.run_steam_pipeline()

        if critic_df is None and CLEAN_CRITIC_FILE.exists():
            print(f"[Pipeline] Loading existing clean Critic reviews from {CLEAN_CRITIC_FILE.name}...")
            critic_df = pd.read_parquet(CLEAN_CRITIC_FILE)
        elif critic_df is None:
            critic_df = self.run_critic_pipeline()

        aggregated_df = aggregate_monthly(steam_df=steam_df, critic_df=critic_df)
        self.save_processed(aggregated_df=aggregated_df)
        return aggregated_df

    def run_full_pipeline(self) -> None:
        """Executes full cleaning and aggregation workflow."""
        critic_df = self.run_critic_pipeline()
        self.run_aggregation_pipeline(critic_df=critic_df)


if __name__ == "__main__":
    pipeline = ReviewDataPipeline()
    pipeline.run_full_pipeline()
