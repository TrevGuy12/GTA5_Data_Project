"""OpenCritic Collector for Grand Theft Auto V (Game ID: 163).

Fetches professional critic reviews, scores, publication metadata, and dates.
Saves raw JSON dump to `data/raw/opencritic_reviews_gta5.json`.
"""

import base64
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from typing import Dict, List, Optional
import requests

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import OPENCRITIC_BASE_URL, RAW_DATA_DIR


class OpenCriticCollector:
    """Handles querying OpenCritic for GTA 5 professional review data."""

    # OpenCritic Client Credentials & Endpoints
    GTA5_GAME_ID = 163
    DEFAULT_API_KEY = "GkAFGoQOVHzhQzZIuXkh9pe94AlYH2yt"

    def __init__(
        self,
        base_url: str = OPENCRITIC_BASE_URL,
        api_key: str = DEFAULT_API_KEY,
        output_dir: Path = RAW_DATA_DIR,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.raw_file = self.output_dir / "opencritic_reviews_gta5.json"

    def _get_headers(self) -> Dict[str, str]:
        """Generates authenticated client headers for OpenCritic."""
        token = "Bearer " + base64.b64encode(self.api_key.encode("utf-8")).decode("utf-8")
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Authorization": token,
            "Referer": "https://opencritic.com/",
            "Accept": "application/json, text/plain, */*",
        }

    def fetch_reviews(self, game_id: int = GTA5_GAME_ID, delay_seconds: float = 0.5) -> List[Dict]:
        """Fetches all critic reviews for the specified game ID using pagination.
        
        Args:
            game_id: OpenCritic game identifier (163 for Grand Theft Auto V).
            delay_seconds: Polite pause between batch requests.
            
        Returns:
            List of all collected critic review records.
        """
        endpoint = f"{self.base_url}/review/game/{game_id}"
        headers = self._get_headers()
        all_reviews = []
        skip = 0

        print(f"[OpenCritic] ========================================================")
        print(f"[OpenCritic] Fetching Critic Reviews for GTA V (Game ID: {game_id})")
        print(f"[OpenCritic] Target API: {endpoint}")
        print(f"[OpenCritic] Output file: {self.raw_file}")
        print(f"[OpenCritic] ========================================================")

        while True:
            params = {"skip": skip}
            try:
                response = requests.get(endpoint, params=params, headers=headers, timeout=15)
                response.raise_for_status()
                data = response.json()

                if not data or not isinstance(data, list):
                    print("[OpenCritic] Reached end of review pages.")
                    break

                all_reviews.extend(data)
                count = len(data)
                print(f"[OpenCritic] Batch saved (+{count} reviews) | Total so far: {len(all_reviews)}")

                if count < 20:
                    # Last partial page returned
                    break

                skip += count
                time.sleep(delay_seconds)

            except requests.exceptions.RequestException as e:
                print(f"[OpenCritic] Network error during fetch at skip={skip}: {e}")
                break

        # Save pristine raw JSON dump
        with open(self.raw_file, "w", encoding="utf-8") as f:
            json.dump(all_reviews, f, indent=2, ensure_ascii=False)

        print(f"[OpenCritic] Collection Complete! Successfully saved {len(all_reviews)} critic reviews.")
        return all_reviews


def main():
    collector = OpenCriticCollector()
    reviews = collector.fetch_reviews()
    print(f"[OpenCritic] Finished. {len(reviews)} reviews saved to {collector.raw_file.name}")


if __name__ == "__main__":
    main()
