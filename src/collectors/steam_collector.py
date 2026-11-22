"""Steam Review Collector for Grand Theft Auto V (AppID: 271590).

Fetches player reviews using the public Steam Store reviews API.
Features:
- Checkpointing & resume capability (saves last cursor and progress).
- Incremental append-only storage to `data/raw/steam_reviews.jsonl`.
- Exponential backoff for rate limits (HTTP 429/503).
- Supports test sampling (e.g., --sample 500) and full ingestion.
"""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from typing import Dict, List, Optional
import urllib.parse
import requests

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import RAW_DATA_DIR, STEAM_APP_ID, STEAM_REVIEWS_URL


class SteamReviewCollector:
    """Handles fetching, paginating, and persisting reviews from Steam's API."""

    def __init__(
        self,
        app_id: int = STEAM_APP_ID,
        output_dir: Path = RAW_DATA_DIR,
    ):
        self.app_id = app_id
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.endpoint = f"https://store.steampowered.com/appreviews/{self.app_id}"
        self.reviews_file = self.output_dir / "steam_reviews.jsonl"
        self.checkpoint_file = self.output_dir / "steam_checkpoint.json"

    def load_checkpoint(self) -> Dict:
        """Loads existing checkpoint if available, or returns default initial state."""
        if self.checkpoint_file.exists():
            try:
                with open(self.checkpoint_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    print(f"[Collector] Found checkpoint. Resuming from cursor: {data.get('cursor', '*')[:20]}...")
                    print(f"[Collector] Previously collected: {data.get('total_collected', 0):,} reviews.")
                    return data
            except Exception as e:
                print(f"[Collector] Warning: Error reading checkpoint ({e}). Starting fresh.")
        return {"cursor": "*", "total_collected": 0, "last_updated": None}

    def save_checkpoint(self, cursor: str, total_collected: int):
        """Saves current pagination state to resume seamlessly if interrupted."""
        checkpoint_data = {
            "cursor": cursor,
            "total_collected": total_collected,
            "last_updated": datetime.utcnow().isoformat(),
        }
        with open(self.checkpoint_file, "w", encoding="utf-8") as f:
            json.dump(checkpoint_data, f, indent=2)

    def fetch_batch(self, cursor: str = "*", num_per_page: int = 100, max_retries: int = 5) -> Optional[dict]:
        """Fetch a single page/batch of reviews with retry logic and exponential backoff."""
        params = {
            "json": 1,
            "filter": "all",
            "language": "all",
            "review_type": "all",
            "purchase_type": "all",
            "num_per_page": num_per_page,
            "cursor": cursor,
            "day_range": 9223372036854775807,  # All-time
        }

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        backoff = 3.0
        for attempt in range(1, max_retries + 1):
            try:
                response = requests.get(self.endpoint, params=params, headers=headers, timeout=20)
                if response.status_code == 429:
                    print(f"[Collector] Rate limited (429). Backing off for {backoff:.1f}s (attempt {attempt}/{max_retries})...")
                    time.sleep(backoff)
                    backoff *= 2.0
                    continue

                response.raise_for_status()
                data = response.json()

                if not data.get("success"):
                    print(f"[Collector] Warning: API returned success=False (attempt {attempt}).")
                    time.sleep(backoff)
                    backoff *= 2.0
                    continue

                return data

            except (requests.exceptions.RequestException, json.JSONDecodeError) as e:
                print(f"[Collector] Request error ({e}) on attempt {attempt}/{max_retries}. Retrying in {backoff:.1f}s...")
                time.sleep(backoff)
                backoff *= 2.0

        print(f"[Collector] Failed to fetch batch after {max_retries} attempts.")
        return None

    def collect(
        self,
        max_reviews: Optional[int] = None,
        delay_seconds: float = 1.0,
        resume: bool = True,
    ) -> int:
        """Paginates and writes reviews directly to jsonl storage.
        
        Args:
            max_reviews: Stop after fetching this many reviews (useful for testing). None for all.
            delay_seconds: Pause between requests to stay within rate limits.
            resume: Whether to resume from the last saved cursor.
            
        Returns:
            Number of reviews collected in this run.
        """
        checkpoint = self.load_checkpoint() if resume else {"cursor": "*", "total_collected": 0}
        cursor = checkpoint.get("cursor", "*")
        total_collected = checkpoint.get("total_collected", 0)
        session_collected = 0

        print(f"[Collector] Starting Steam review collection for GTA V (AppID: {self.app_id})")
        print(f"[Collector] Target storage: {self.reviews_file}")
        if max_reviews:
            print(f"[Collector] Run limit: {max_reviews:,} reviews")

        with open(self.reviews_file, "a", encoding="utf-8") as outfile:
            while True:
                # Check if we reached the requested limit
                if max_reviews and session_collected >= max_reviews:
                    print(f"[Collector] Reached target limit of {max_reviews:,} reviews for this session.")
                    break

                batch_data = self.fetch_batch(cursor=cursor)
                if not batch_data:
                    print("[Collector] Aborting run due to repeated request failures.")
                    break

                reviews = batch_data.get("reviews", [])
                if not reviews:
                    print("[Collector] No more reviews returned by API. Collection complete!")
                    break

                # Stream reviews line by line to JSONL file
                for rev in reviews:
                    outfile.write(json.dumps(rev, ensure_ascii=False) + "\n")

                outfile.flush()

                new_cursor = batch_data.get("cursor")
                count = len(reviews)
                session_collected += count
                total_collected += count

                # Check if cursor is exhausted or stuck in a loop
                if not new_cursor or new_cursor == cursor:
                    print("[Collector] End of cursor pagination reached.")
                    self.save_checkpoint(cursor, total_collected)
                    break

                cursor = new_cursor
                self.save_checkpoint(cursor, total_collected)

                print(
                    f"[Collector] Batch saved: +{count} reviews | "
                    f"Session total: {session_collected:,} | "
                    f"Overall total: {total_collected:,}"
                )

                time.sleep(delay_seconds)

        print(f"[Collector] Finished. Total reviews collected in this session: {session_collected:,}.")
        return session_collected


def main():
    parser = argparse.ArgumentParser(description="Collect Steam user reviews for GTA 5.")
    parser.add_argument(
        "--sample",
        type=int,
        default=None,
        help="Collect a small sample (e.g. 500 reviews) for testing.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Collect all historical reviews until exhausted.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay in seconds between API requests (default 1.0s).",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Ignore checkpoint and start from cursor '*'.",
    )

    args = parser.parse_args()

    # Determine collection limit
    limit = args.sample
    if not limit and not args.all:
        print("[Collector] Note: Neither --sample nor --all specified.")
        print("[Collector] Defaulting to a safe sample of 200 reviews for verification.")
        print("[Collector] (Run with --sample <N> or --all for larger collections)")
        limit = 200

    collector = SteamReviewCollector()
    collector.collect(
        max_reviews=limit,
        delay_seconds=args.delay,
        resume=not args.no_resume,
    )


if __name__ == "__main__":
    main()
