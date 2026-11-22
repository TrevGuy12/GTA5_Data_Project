"""Steam Review Collector for Grand Theft Auto V (AppID: 271590).

Fetches player reviews using the public Steam Store reviews API.
API Docs / Endpoint: https://store.steampowered.com/appreviews/<appid>?json=1
"""

import time
import requests
from config import STEAM_APP_ID, STEAM_REVIEWS_URL, RAW_DATA_DIR


class SteamReviewCollector:
    """Handles fetching and paginating user reviews from the Steam API."""

    def __init__(self, app_id: int = STEAM_APP_ID):
        self.app_id = app_id
        self.endpoint = f"https://store.steampowered.com/appreviews/{self.app_id}"

    def fetch_batch(self, cursor: str = "*", num_per_page: int = 100) -> dict:
        """Fetch a single page/batch of reviews from Steam API.
        
        Args:
            cursor: Pagination cursor provided by the previous Steam response.
            num_per_page: Number of reviews per page (max 100).
            
        Returns:
            dict containing review list, cursor, and query summary.
        """
        params = {
            "json": 1,
            "filter": "all",
            "language": "all",
            "review_type": "all",
            "purchase_type": "all",
            "num_per_page": num_per_page,
            "cursor": cursor,
            "day_range": 9223372036854775807,  # All time
        }
        response = requests.get(self.endpoint, params=params, timeout=15)
        response.raise_for_status()
        return response.json()

    def fetch_all(self, max_reviews: int = None, delay_seconds: float = 1.0):
        """Paginate and collect reviews until exhausted or max_reviews reached."""
        # Skeleton implementation - to be completed during implementation step
        pass


if __name__ == "__main__":
    print(f"Initialized SteamReviewCollector for AppID: {STEAM_APP_ID}")
