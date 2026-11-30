"""Central configuration file for GTA 5 Review Data Project."""

import importlib
import os
from pathlib import Path

# Load optional .env file for PostgreSQL credentials
try:
    importlib.import_module("dotenv").load_dotenv()
except ImportError:
    pass

# Base Paths
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Processed Dataset Files (Parquet & CSV for fast Python / Pandas manipulation)
CLEAN_STEAM_FILE = PROCESSED_DATA_DIR / "clean_steam_reviews.parquet"
CLEAN_CRITIC_FILE = PROCESSED_DATA_DIR / "clean_critic_reviews.parquet"
AGGREGATED_TIMELINE_CSV = PROCESSED_DATA_DIR / "aggregated_rating_timeline.csv"
AGGREGATED_TIMELINE_PARQUET = PROCESSED_DATA_DIR / "aggregated_rating_timeline.parquet"

# PostgreSQL Configuration (Serving database for the website)
PG_HOST = os.getenv("PG_HOST", "localhost")
PG_PORT = int(os.getenv("PG_PORT") or "5432")
PG_DB = os.getenv("PG_DB", "gta5_reviews")
PG_USER = os.getenv("PG_USER", "postgres")
PG_PASSWORD = os.getenv("PG_PASSWORD", "postgres")

def get_postgres_uri() -> str:
    """Returns SQLAlchemy connection string for PostgreSQL."""
    return f"postgresql://{PG_USER}:{PG_PASSWORD}@{PG_HOST}:{PG_PORT}/{PG_DB}"

# Steam API Configuration
# GTA V AppID on Steam is 271590
# Official Steamworks Web API endpoint for user reviews
STEAM_APP_ID = 271590
STEAM_REVIEWS_URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"

# OpenCritic Configuration
OPENCRITIC_BASE_URL = "https://api.opencritic.com/api"

# Project Constants & Significant Timeline Milestones for GTA V
KEY_MILESTONES = [
    {"date": "2013-09-17", "event": "Initial Release (PS3 & Xbox 360)"},
    {"date": "2013-10-01", "event": "GTA Online Launch"},
    {"date": "2014-11-18", "event": "PS4 & Xbox One Release"},
    {"date": "2015-03-10", "event": "Heists Update Released"},
    {"date": "2015-04-14", "event": "PC Release on Steam"},
    {"date": "2017-06-14", "event": "Take-Two OpenIV Cease & Desist (Review Bomb Period)"},
    {"date": "2019-07-23", "event": "Diamond Casino & Resort Update"},
    {"date": "2020-05-14", "event": "Epic Games Free GTA V Giveaway"},
    {"date": "2020-12-15", "event": "Cayo Perico Heist Update"},
    {"date": "2022-03-15", "event": "Expanded & Enhanced (PS5 & Xbox Series X/S)"},
    {"date": "2023-12-05", "event": "GTA VI Reveal Trailer (Renewed GTA V interest)"},
]
