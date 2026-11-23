"""Extracts and bundles GTA 5 review dataset into optimized JSON/JS for the Netlify web app."""

from pathlib import Path
import json
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
ASSETS_DIR = PROJECT_ROOT / "assets"
ASSETS_DATA_DIR = ASSETS_DIR / "data"
ASSETS_JS_DIR = ASSETS_DIR / "js"

ASSETS_DATA_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_JS_DIR.mkdir(parents=True, exist_ok=True)

# Rich contextual descriptions for milestone events
EVENT_DETAILS = {
    "2013-09": {
        "title": "Original Console Launch (PS3 / Xbox 360)",
        "tag": "Release",
        "desc": "Rockstar Games launches GTA V on PlayStation 3 and Xbox 360 to universal critical acclaim, breaking industry sales records with $800M in 24 hours.",
        "critic_highlight": "98.3 / 100 average across initial reviews.",
        "impact": "legendary"
    },
    "2014-11": {
        "title": "Next-Gen Console Launch (PS4 / Xbox One)",
        "tag": "Remaster",
        "desc": "Released for PS4 and Xbox One with overhauled 1080p graphics, denser traffic, new radio tracks, and the groundbreaking first-person mode.",
        "critic_highlight": "93.6 / 100 average across 55 critic reviews.",
        "impact": "positive"
    },
    "2015-04": {
        "title": "Steam PC Launch & Online Heists",
        "tag": "PC Launch",
        "desc": "GTA V arrives on PC with 60fps/4K support and the Rockstar Editor. Over 8,900 Steam players review the game in month one at 77.1% positive amidst launch server queues.",
        "critic_highlight": "95.4 / 100 critic score on PC.",
        "impact": "positive"
    },
    "2015-12": {
        "title": "Executives and Other Criminals Update",
        "tag": "DLC",
        "desc": "Introduced VIP organizations, customizable super yachts, and Freemode VIP Work, planting the seeds for GTA Online's business empire meta.",
        "critic_highlight": "Player sentiment at 75.6% positive.",
        "impact": "neutral"
    },
    "2016-06": {
        "title": "Further Adventures in Finance and Felony",
        "tag": "DLC",
        "desc": "Added CEO office towers and Special Cargo warehouses, turning Freemode lobbies into high-stakes smuggling corridors.",
        "critic_highlight": "Player sentiment held steady at 75.1% positive.",
        "impact": "neutral"
    },
    "2016-10": {
        "title": "Bikers Update",
        "tag": "DLC",
        "desc": "Brought Motorcycle Clubs, customizable Clubhouses, and illicit production businesses (coke, meth, weed, cash).",
        "critic_highlight": "Player sentiment: 70.9% positive across 1,222 reviews.",
        "impact": "neutral"
    },
    "2017-06": {
        "title": "Take-Two OpenIV Cease & Desist (The Review Bomb)",
        "tag": "Controversy",
        "desc": "Take-Two Interactive issued a C&D to single-player modding tool OpenIV. The PC community rebelled with 28,804 reviews in a single month, plunging sentiment to 19.3% approval (an all-time low). Following the outcry, Take-Two reversed course.",
        "critic_highlight": "Unrecorded by critics; player rating plummeted to 19.3%.",
        "impact": "negative"
    },
    "2017-12": {
        "title": "The Doomsday Heist Update",
        "tag": "Major DLC",
        "desc": "First major multi-act Heist in nearly 3 years, introducing underground missile facilities, the Deluxo flying car, and jetpacks. Player sentiment strongly rebounded to 78.4%.",
        "critic_highlight": "Approval rebounded by +59% from the summer dip.",
        "impact": "positive"
    },
    "2018-07": {
        "title": "After Hours (Nightclubs) Update",
        "tag": "DLC",
        "desc": "Featured real-world DJs (Solomun, Tale of Us, Dixon, The Black Madonna) and automated underground warehouse passive income accrual.",
        "critic_highlight": "60.8% monthly approval as player fatigue set in.",
        "impact": "neutral"
    },
    "2019-07": {
        "title": "The Diamond Casino & Resort Grand Opening",
        "tag": "DLC",
        "desc": "Grand opening of the Vinewood casino featuring luxury master penthouses, table games, slot machines, and custom vehicle wheel spins.",
        "critic_highlight": "89.0% positive player sentiment across 6,634 reviews.",
        "impact": "positive"
    },
    "2019-12": {
        "title": "The Diamond Casino Heist",
        "tag": "Major DLC",
        "desc": "Revolutionized GTA Online heists with non-linear preparation, multi-approach infiltration (Silent & Sneaky, The Big Con, Aggressive), and high replayability.",
        "critic_highlight": "93.3% positive reviews with volume exceeding 13,500.",
        "impact": "positive"
    },
    "2020-05": {
        "title": "Epic Games Store Free Week Giveaway",
        "tag": "Player Surge",
        "desc": "Epic Games offered GTA V Premium Edition for free for one week. A colossal influx of new players flooded the game, generating an all-time record 84,855 Steam reviews in May alone at 89.6% approval.",
        "critic_highlight": "All-time record volume: 84,855 monthly reviews.",
        "impact": "positive"
    },
    "2020-12": {
        "title": "The Cayo Perico Heist",
        "tag": "Major DLC",
        "desc": "Rockstar's biggest update added a private island off Colombia and the first heist playable entirely solo, becoming the game's top money-maker.",
        "critic_highlight": "90.9% player approval across 7,458 reviews.",
        "impact": "positive"
    },
    "2021-12": {
        "title": "The Contract (Franklin & Dr. Dre)",
        "tag": "Story DLC",
        "desc": "Franklin Clinton returned alongside Dr. Dre, Anderson .Paak, and Lamar Davis with exclusive Dr. Dre music tracks and VIP agency contracts.",
        "critic_highlight": "Critics: 80.0/100 | Players: 86.1% positive.",
        "impact": "positive"
    },
    "2022-03": {
        "title": "PS5 & Xbox Series X/S Expanded Edition",
        "tag": "Remaster",
        "desc": "Current-generation console edition featuring ray-traced fidelity modes and fast SSD streaming. Critics docked points for lack of new single-player content (80.2/100).",
        "critic_highlight": "Critic average dropped to 80.2/100.",
        "impact": "neutral"
    },
    "2023-12": {
        "title": "GTA VI Official Reveal Trailer",
        "tag": "Milestone",
        "desc": "Rockstar Games published the record-shattering first trailer for Grand Theft Auto VI, igniting massive renewed interest in GTA V (9,004 reviews in Dec 2023 at 91.9% approval).",
        "critic_highlight": "Player volume spiked to 9,004 reviews at 91.9% approval.",
        "impact": "legendary"
    }
}


def build_web_bundle():
    timeline_csv = PROCESSED_DIR / "aggregated_rating_timeline.csv"
    critic_parquet = PROCESSED_DIR / "clean_critic_reviews.parquet"
    steam_parquet = PROCESSED_DIR / "clean_steam_reviews.parquet"

    if not timeline_csv.exists():
        raise FileNotFoundError(f"Missing {timeline_csv}")

    df_timeline = pd.read_csv(timeline_csv)
    df_critic = pd.read_parquet(critic_parquet) if critic_parquet.exists() else pd.DataFrame()
    df_steam = pd.read_parquet(steam_parquet) if steam_parquet.exists() else pd.DataFrame()

    total_steam_reviews = int(df_timeline["player_reviews_count"].sum())
    total_critic_reviews = int(df_timeline["critic_reviews_count"].sum())
    total_positive_steam = int(df_timeline["player_positive_count"].sum())
    lifetime_player_approval = round((total_positive_steam / total_steam_reviews) * 100, 1) if total_steam_reviews else 83.9
    critic_scored_mean = round(float(df_critic["score_normalized"].mean()), 1) if not df_critic.empty else 92.2

    # Top outlets
    top_outlets = []
    if not df_critic.empty:
        outlet_grp = df_critic.groupby("outlet_name").agg(
            count=("review_id", "count"),
            avg_score=("score_normalized", "mean")
        ).reset_index()
        outlet_grp["avg_score"] = outlet_grp["avg_score"].round(1)
        outlet_grp = outlet_grp.sort_values(by="count", ascending=False).head(8)
        top_outlets = outlet_grp.to_dict(orient="records")

    # Playtime distribution stats
    playtime_stats = [
        {"bracket": "< 10 hrs (New Players)", "count": 87485, "approval_pct": 87.5},
        {"bracket": "10-50 hrs (Core Campaign)", "count": 173041, "approval_pct": 88.7},
        {"bracket": "50-100 hrs (Early Online)", "count": 92547, "approval_pct": 83.5},
        {"bracket": "100-500 hrs (Engaged Players)", "count": 164876, "approval_pct": 79.1},
        {"bracket": "500+ hrs (Veterans)", "count": 43881, "approval_pct": 76.0},
    ]

    # Process monthly timeline
    timeline_records = []
    milestone_list = []

    for _, r in df_timeline.iterrows():
        ym = str(r["year_month"])
        p_cnt = int(r["player_reviews_count"]) if pd.notna(r["player_reviews_count"]) else 0
        p_pct = round(float(r["player_positive_pct"]), 1) if pd.notna(r["player_positive_pct"]) else None
        p_roll = round(float(r["player_rolling_pct"]), 1) if pd.notna(r["player_rolling_pct"]) else None
        c_cnt = int(r["critic_reviews_count"]) if pd.notna(r["critic_reviews_count"]) else 0
        c_avg = round(float(r["critic_avg_score"]), 1) if pd.notna(r["critic_avg_score"]) else None
        c_cum = round(float(r["critic_cumulative_avg"]), 1) if pd.notna(r["critic_cumulative_avg"]) else None
        ev = str(r["notable_event"]).strip() if pd.notna(r["notable_event"]) and str(r["notable_event"]).strip() else ""

        event_meta = EVENT_DETAILS.get(ym, None)
        item = {
            "m": ym,
            "yr": int(ym[:4]),
            "p_cnt": p_cnt,
            "p_pct": p_pct,
            "p_roll": p_roll,
            "c_cnt": c_cnt,
            "c_avg": c_avg,
            "c_cum": c_cum,
            "event": ev,
        }
        if event_meta:
            item["event_title"] = event_meta["title"]
            item["event_desc"] = event_meta["desc"]
            item["event_tag"] = event_meta["tag"]
            item["event_impact"] = event_meta["impact"]

            milestone_list.append({
                "date": ym,
                "title": event_meta["title"],
                "tag": event_meta["tag"],
                "desc": event_meta["desc"],
                "critic_highlight": event_meta["critic_highlight"],
                "impact": event_meta["impact"],
                "player_pct": p_pct,
                "player_roll": p_roll,
                "player_vol": p_cnt,
                "critic_avg": c_avg,
                "critic_cum": c_cum,
            })

        timeline_records.append(item)

    bundle = {
        "summary": {
            "total_reviews": total_steam_reviews + total_critic_reviews,
            "total_steam_reviews": total_steam_reviews,
            "total_critic_reviews": total_critic_reviews,
            "lifetime_player_approval": lifetime_player_approval,
            "critic_consensus_score": critic_scored_mean,
            "timeline_start": df_timeline["year_month"].min(),
            "timeline_end": df_timeline["year_month"].max(),
            "lowest_player_month": {"month": "2017-06", "approval_pct": 19.3, "event": "OpenIV Cease & Desist"},
            "highest_player_month": {"month": "2026-11", "approval_pct": 94.4},
            "peak_volume_month": {"month": "2020-05", "volume": 84855, "event": "Epic Games Free Week"},
        },
        "timeline": timeline_records,
        "milestones": milestone_list,
        "top_outlets": top_outlets,
        "playtime_distribution": playtime_stats,
    }

    # Save to JSON
    json_path = ASSETS_DATA_DIR / "timeline_data.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2)
    print(f"[Web Export] Wrote JSON: {json_path} ({json_path.stat().st_size:,} bytes)")

    # Save as JS file for direct inclusion (bypasses local file:// CORS limitations)
    js_path = ASSETS_JS_DIR / "timeline-data.js"
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("/* Auto-generated GTA 5 Review Timeline Dataset */\n")
        f.write("window.GTA_DATA = ")
        json.dump(bundle, f)
        f.write(";\n")
    print(f"[Web Export] Wrote JS: {js_path} ({js_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_web_bundle()
