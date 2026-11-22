# GTA 5 Review Data Project: Critics vs. Players Timeline Analysis

## Overview
This project collects, normalizes, and analyzes review data for **Grand Theft Auto V** from both:
- **Player Perspective**: Steam User Reviews (over time from 2015 to present).
- **Critic Perspective**: Professional reviews aggregated via OpenCritic / Metacritic across releases (PS3/360, PS4/One, PC, PS5/Series X).

The core deliverable is an interactive, comparative time-series graph highlighting how sentiment diverges or aligns over more than a decade of updates, re-releases, and community controversies.

---

## Architecture: DuckDB (OLAP) ➔ PostgreSQL (OLTP) ➔ Website

```text
[Steam & OpenCritic APIs]
         │
         ▼
 ┌───────────────┐
 │   DuckDB      │  ◄── (Heavy Lifting / OLAP Engine)
 └───────┬───────┘      • Ingests raw review data
         │              • Normalizes diverse review scores (0–100 scale)
         │              • Fast monthly aggregations (1.5M+ rows)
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
│   ├── raw/                  # Storage for pristine API responses
│   ├── processed/            # Cleaned, filtered CSV/Parquet files
│   └── gta5_analytics.duckdb # Local DuckDB database file
│
├── src/
│   ├── collectors/           # Data scraping and API fetching logic
│   │   ├── steam_collector.py       # Paginates through Steam's Store Reviews API
│   │   └── opencritic_collector.py  # Fetches OpenCritic review scores & publish dates
│   │
│   ├── processing/           # Data cleaning & normalization pipeline
│   │   ├── duckdb_manager.py        # DuckDB table initialization and queries
│   │   ├── normalizer.py            # Converts different rating scales to a standard 0–100 scale
│   │   ├── aggregator.py            # Groups data into monthly/quarterly time buckets for trends
│   │   └── export_to_postgres.py    # Bridges clean aggregated data to PostgreSQL
│   │
│   └── visualization/        # Graph generation & dashboard
│       └── plot_trends.py           # Generates dual-axis interactive time-series graphs
│
├── notebooks/                # Jupyter / exploratory notebooks for quick data inspection
│   └── exploratory_analysis.ipynb
│
├── .env.example              # Template for PostgreSQL connection settings
├── config.py                 # API endpoints, DB configs, AppID, and GTA 5 milestones
├── requirements.txt          # Python dependencies (requests, duckdb, psycopg2, plotly, etc.)
└── README.md                 # Project documentation and setup instructions
```

---

## Database Schemas

### 1. `raw_steam_reviews` (DuckDB)
- `review_id` (VARCHAR PRIMARY KEY)
- `voted_up` (BOOLEAN: 1 = Positive, 0 = Negative)
- `playtime_at_review_hours` (DOUBLE)
- `timestamp_created` (BIGINT: Unix timestamp)
- `review_date` (DATE: YYYY-MM-DD)
- `votes_helpful` (INTEGER)
- `weighted_vote_score` (DOUBLE)
- `steam_purchase` (BOOLEAN)

### 2. `raw_critic_reviews` (DuckDB)
- `review_id` (VARCHAR PRIMARY KEY)
- `outlet_name` (VARCHAR)
- `critic_name` (VARCHAR)
- `score_raw` (VARCHAR)
- `score_normalized` (DOUBLE: 0.0 - 100.0)
- `review_date` (DATE: YYYY-MM-DD)
- `platform` (VARCHAR)
- `url` (VARCHAR)

### 3. `aggregated_rating_timeline` (DuckDB & PostgreSQL)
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
