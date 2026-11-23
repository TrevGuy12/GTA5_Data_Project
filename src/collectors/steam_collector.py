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
import signal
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
from src.processing.pipeline import ReviewDataPipeline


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
        self.endpoint = STEAM_REVIEWS_URL
        self.reviews_file = self.output_dir / "steam_reviews.jsonl"
        self.checkpoint_file = self.output_dir / "steam_checkpoint.json"
        self.pid_file = self.output_dir / "collector.pid"

    def acquire_lock(self) -> bool:
        """Ensures only a single instance of the collector runs at any time."""
        import os
        if self.pid_file.exists():
            try:
                old_pid = int(self.pid_file.read_text().strip())
                # Check if process is still alive
                os.kill(old_pid, 0)
                print(f"[Collector] ⛔ ERROR: Collector is already running under PID {old_pid}!")
                print("[Collector] Exiting immediately to prevent dual-instance conflict.")
                return False
            except (OSError, ValueError):
                # Stale PID file from an old crash/restart
                pass
        self.pid_file.write_text(str(os.getpid()))
        return True

    def release_lock(self):
        """Removes the PID lock on exit."""
        if self.pid_file.exists():
            try:
                self.pid_file.unlink()
            except Exception:
                pass

    def load_seen_ids(self) -> set:
        """Loads all existing review IDs from the JSONL file to prevent any duplicates."""
        seen = set()
        if self.reviews_file.exists():
            try:
                with open(self.reviews_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            data = json.loads(line)
                            rec_id = str(data.get("recommendationid"))
                            if rec_id:
                                seen.add(rec_id)
                print(f"[Collector] Loaded {len(seen):,} existing unique review IDs (duplicate guard active).")
            except Exception as e:
                print(f"[Collector] Notice loading existing IDs: {e}")
        return seen

    def load_checkpoint(self) -> Dict:
        """Loads existing checkpoint if available, or returns default initial state."""
        if self.checkpoint_file.exists():
            try:
                with open(self.checkpoint_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    cursor = data.get("cursor", "*")
                    # If cursor was from the 365-day capped run, start full historical sweep with 'recent' filter
                    if cursor == "AoIFQH6AAAAAAAB2vcK1Bg==":
                        print("[Collector] Switching from 365-day capped run to full historical sweep (filter='recent', day_range=0).")
                        print("[Collector] Starting pagination from '*' with all 23,437 existing IDs guarded against duplicates.")
                        data["cursor"] = "*"
                    else:
                        print(f"[Collector] Found checkpoint. Resuming from cursor: {cursor[:20]}...")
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
            "appid": self.app_id,
            "filter": "recent",
            "language": "all",
            "review_type": "all",
            "purchase_type": "all",
            "num_per_page": num_per_page,
            "cursor": cursor,
            "day_range": 0,  # 0 = No limit (searches all historical reviews back to 2015)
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

                # Steamworks returns payload inside 'response'
                resp_payload = data.get("response", data)

                return resp_payload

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
        batch_report_size: int = 500,
        auto_clean: bool = False,
    ) -> int:
        """Paginates and writes reviews directly to jsonl storage.
        
        Args:
            max_reviews: Stop after fetching this many reviews. None for all.
            delay_seconds: Pause between requests to stay within rate limits.
            resume: Whether to resume from the last saved cursor.
            batch_report_size: Report milestone progress every N reviews (default 500).
            auto_clean: Automatically run cleaning pipeline to update clean parquet file.
            
        Returns:
            Number of reviews collected in this run.
        """
        seen_ids = self.load_seen_ids()
        if not self.acquire_lock():
            return 0

        checkpoint = self.load_checkpoint() if resume else {"cursor": "*", "total_collected": 0}
        cursor = checkpoint.get("cursor", "*")
        total_collected = len(seen_ids) if seen_ids else checkpoint.get("total_collected", 0)
        session_collected = 0

        # Graceful interruption handler
        stop_requested = [False]

        def handle_signal(sig, frame):
            print("\n[Collector] Interruption signal received. Gracefully saving checkpoint and wrapping up...")
            stop_requested[0] = True
            self.release_lock()

        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)

        print(f"[Collector] ========================================================")
        print(f"[Collector] Starting Steam Review Collection for GTA V (AppID: {self.app_id})")
        print(f"[Collector] Output file: {self.reviews_file}")
        print(f"[Collector] Checkpoint:  {self.checkpoint_file}")
        print(f"[Collector] Current starting count: {total_collected:,} reviews")
        if max_reviews:
            print(f"[Collector] Target limit for this run: {max_reviews:,} reviews")
        else:
            print(f"[Collector] Mode: FULL COLLECTION (pulling all historical reviews in batches of {batch_report_size})")
        print(f"[Collector] ========================================================")

        last_reported_milestone = total_collected

        with open(self.reviews_file, "a", encoding="utf-8") as outfile:
            while not stop_requested[0]:
                if max_reviews and session_collected >= max_reviews:
                    print(f"[Collector] Reached target limit of {max_reviews:,} reviews for this session.")
                    break

                batch_data = self.fetch_batch(cursor=cursor)
                if not batch_data:
                    print("[Collector] Aborting run due to repeated request failures.")
                    break

                reviews = batch_data.get("reviews", [])
                if not reviews:
                    print("[Collector] No more reviews returned by API. Complete historical collection reached!")
                    break

                # Stream reviews line by line to JSONL file (strict deduplication)
                new_saved = 0
                for rev in reviews:
                    rec_id = str(rev.get("recommendationid"))
                    if rec_id in seen_ids:
                        continue
                    seen_ids.add(rec_id)
                    outfile.write(json.dumps(rev, ensure_ascii=False) + "\n")
                    new_saved += 1

                outfile.flush()

                new_cursor = batch_data.get("cursor")
                count = len(reviews)
                session_collected += new_saved
                total_collected = len(seen_ids)

                # Check if cursor is exhausted or stuck in a loop
                if not new_cursor or new_cursor == cursor:
                    print("[Collector] End of cursor pagination reached.")
                    self.save_checkpoint(cursor, total_collected)
                    break

                cursor = new_cursor
                self.save_checkpoint(cursor, total_collected)

                # Batch milestone report every 500 reviews
                if (total_collected - last_reported_milestone) >= batch_report_size:
                    batches_completed = total_collected // batch_report_size
                    print(
                        f"[Collector] ⭐ [Batch #{batches_completed}] Completed {batch_report_size}-review batch! "
                        f"| Total Collected: {total_collected:,} "
                        f"| Session: +{session_collected:,}"
                    )
                    last_reported_milestone = total_collected

                    # Periodically auto-clean every 2,500 reviews
                    if auto_clean and total_collected % 2500 == 0:
                        try:
                            print(f"[Collector] Triggering periodic pipeline cleaning at {total_collected:,} reviews...")
                            ReviewDataPipeline().run_steam_pipeline()
                        except Exception as e:
                            print(f"[Collector] Auto-clean notice: {e}")
                else:
                    print(
                        f"[Collector] Page saved (+{count}) | "
                        f"Session: +{session_collected:,} | "
                        f"Total: {total_collected:,}"
                    )

                time.sleep(delay_seconds)

        self.save_checkpoint(cursor, total_collected)
        self.release_lock()
        if auto_clean and session_collected > 0:
            print(f"[Collector] Running final data cleaning pipeline for all {total_collected:,} reviews...")
            try:
                ReviewDataPipeline().run_steam_pipeline()
            except Exception as e:
                print(f"[Collector] Auto-clean notice: {e}")

        print(f"[Collector] Run complete. Total reviews in storage: {total_collected:,} (+{session_collected:,} this session).")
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
        "--batch-size",
        type=int,
        default=500,
        help="Report progress and milestones every N reviews (default 500).",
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
