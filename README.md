# GTA 5 Review Data Project: Critics vs. Players Timeline Analysis

## Overview
This project collects, normalizes, and analyzes review data for **Grand Theft Auto V** from both:
- **Player Perspective**: Steam User Reviews (over time from 2015 to present).
- **Critic Perspective**: Professional reviews aggregated via OpenCritic / Metacritic across releases (PS3/360, PS4/One, PC, PS5/Series X).

The core deliverable is an interactive, comparative time-series graph highlighting how sentiment diverges or aligns over more than a decade of updates, re-releases, and community controversies.

---

## Architecture: Python (Pandas / Parquet) ➔ PostgreSQL (OLTP) ➔ Website

```text
[Steam & OpenCritic APIs]
         │
         ▼
 ┌───────────────┐
 │ Pure Python   │  ◄── (Processing & Data Wrangling via Pandas)
 └───────┬───────┘      • Ingests raw review JSON/CSV responses
         │              • Normalizes diverse review scores (0–100 scale)
         │              • Flexible Python transformations, filtering & aggregations
         │              • Local Parquet/CSV caching in data/processed/
         │
         ▼ (Sync Clean Tables)
 ┌───────────────┐
 │  PostgreSQL   │  ◄── (Web Serving / OLTP Layer)
 └───────┬───────┘      • Stores clean aggregated tables & key stats
         │              • Fast indexed reads for web APIs & frontend
         │
         ▼
 ┌───────────────┐
 │   Web App     │  ◄── (Interactive Dashboard / Frontend)
 └───────────────┘      • Renders interactive graphs & charts
```

---

## Folder Structure

```text
GTA5_Data_Project/
│
├── data/
│   ├── raw/                  # Storage for pristine API responses (JSON/CSV)
│   └── processed/            # Cleaned, filtered Parquet/CSV files (Python / Pandas ready)
│
├── src/
│   ├── collectors/           # Data scraping and API fetching logic
│   │   ├── steam_collector.py       # Paginates through Steam's Store Reviews API
│   │   └── opencritic_collector.py  # Fetches OpenCritic review scores & publish dates
│   │
│   ├── processing/           # Data cleaning & normalization pipeline
│   │   ├── pipeline.py              # Pure Python / Pandas pipeline orchestrator
│   │   ├── normalizer.py            # Converts different rating scales to a standard 0–100 scale
│   │   ├── aggregator.py            # Groups data into monthly/quarterly time buckets for trends
│   │   └── export_to_postgres.py    # Bridges clean aggregated data directly to PostgreSQL
│   │
│   └── visualization/        # Graph generation & dashboard
│       └── plot_trends.py           # Generates dual-axis interactive time-series graphs
│
├── notebooks/                # Jupyter / exploratory notebooks for quick data inspection
│   └── data_sanity_check.py  # Interactive Python sanity check sandbox
│
├── .env.example              # Template for PostgreSQL connection settings
├── config.py                 # API endpoints, DB configs, AppID, and GTA 5 milestones
├── requirements.txt          # Python dependencies (requests, pandas, pyarrow, sqlalchemy, etc.)
└── README.md                 # Project documentation and setup instructions
```

---

## Datasets & Schemas

### 1. `clean_steam_reviews`
- `review_id` (str: unique Steam recommendation ID)
- `voted_up` (bool: True = Positive, False = Negative)
- `playtime_at_review_hours` (float)
- `timestamp_created` (int: Unix timestamp)
- `review_date` (date: YYYY-MM-DD)
- `votes_helpful` (int)
- `weighted_vote_score` (float)
- `steam_purchase` (bool)

### 2. `clean_critic_reviews`
- `review_id` (str: unique ID)
- `outlet_name` (str)
- `critic_name` (str)
- `score_raw` (str)
- `score_normalized` (float: 0.0 - 100.0)
- `review_date` (date: YYYY-MM-DD)
- `platform` (str)
- `url` (str)

### 3. `aggregated_rating_timeline` (PostgreSQL & CSV)
- `time_period` (VARCHAR PRIMARY KEY: YYYY-MM)
- `year` (INTEGER)
- `month` (INTEGER)
- `player_review_count` (INTEGER)
- `player_positive_pct` (DOUBLE: 0.0 - 100.0)
- `player_rolling_avg_pct` (DOUBLE)
- `critic_review_count` (INTEGER)
- `critic_avg_score` (DOUBLE: 0.0 - 100.0)
- `notable_event` (VARCHAR: Game update, controversy, re-release annotation)

---

## Configuration & Setup

1. Copy `.env.example` to `.env` and fill in your PostgreSQL details:
   ```bash
   cp .env.example .env
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Initialize DuckDB schema:
   ```bash
   python src/processing/duckdb_manager.py
   ```
