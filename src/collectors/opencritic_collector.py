"""OpenCritic Collector for Grand Theft Auto V.

Fetches professional critic reviews and review metadata for GTA V.
"""

import requests
from config import OPENCRITIC_BASE_URL, RAW_DATA_DIR


class OpenCriticCollector:
    """Handles querying OpenCritic for critic review data and publications."""

    def __init__(self, base_url: str = OPENCRITIC_BASE_URL):
        self.base_url = base_url

    def search_game(self, game_name: str = "Grand Theft Auto V") -> list:
        """Search OpenCritic for game entries and retrieve game IDs."""
        endpoint = f"{self.base_url}/game/search"
        params = {"criteria": game_name}
        response = requests.get(endpoint, params=params, timeout=15)
        response.raise_for_status()
        return response.json()

    def fetch_game_reviews(self, game_id: int) -> list:
        """Fetch all individual critic reviews for a specific game ID."""
        # Skeleton implementation - to be completed during implementation step
        pass


if __name__ == "__main__":
    print(f"Initialized OpenCriticCollector targeting {OPENCRITIC_BASE_URL}")
