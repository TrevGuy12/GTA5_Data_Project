"""Interactive time-series graphing for GTA 5 ratings.

Produces dual-line plots comparing Critic scores vs. Player approval over time,
complete with event markers for major milestones, DLC releases, and controversies.
"""

from pathlib import Path
import sys
from typing import Optional
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import AGGREGATED_TIMELINE_CSV, PROCESSED_DATA_DIR


def generate_comparison_plot(
    aggregated_df: Optional[pd.DataFrame] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Generates an interactive Plotly graph comparing player sentiment vs. critic scores.
    
    Args:
        aggregated_df: DataFrame loaded from aggregated_rating_timeline.csv.
        output_path: Path where HTML should be written.
        
    Returns:
        Path to the generated HTML file.
    """
    if aggregated_df is None or aggregated_df.empty:
        if AGGREGATED_TIMELINE_CSV.exists():
            aggregated_df = pd.read_csv(AGGREGATED_TIMELINE_CSV)
        else:
            raise FileNotFoundError(f"Timeline CSV not found at {AGGREGATED_TIMELINE_CSV}")

    if output_path is None:
        output_path = PROCESSED_DATA_DIR / "critics_vs_players_timeline.html"

    # Create figure with 2 subplots: top = score timeline, bottom = review volume
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=(
            "<b>Player Sentiment vs. Critic Scores (0–100 Scale)</b>",
            "<b>Monthly Review Volume (Steam Players & OpenCritic Reviewers)</b>",
        ),
        row_heights=[0.70, 0.30],
    )

    # 1. Top Subplot: Critic Standing & Player Sentiment
    # A. Critic Monthly Average (scatter with large markers)
    critic_points = aggregated_df[aggregated_df["critic_reviews_count"] > 0]
    fig.add_trace(
        go.Scatter(
            x=critic_points["year_month"],
            y=critic_points["critic_avg_score"],
            mode="markers+text",
            name="Critic Monthly Avg (0–100)",
            text=critic_points["critic_avg_score"].apply(lambda v: f"{v:.0f}"),
            textposition="top center",
            marker=dict(size=11, color="#f59e0b", symbol="diamond", line=dict(width=1.5, color="#78350f")),
            hovertemplate="<b>Critic Score</b>: %{y:.1f}/100<br>Reviews: %{customdata}<extra></extra>",
            customdata=critic_points["critic_reviews_count"],
        ),
        row=1,
        col=1,
    )

    # B. Cumulative Critic Score Benchmark
    fig.add_trace(
        go.Scatter(
            x=aggregated_df["year_month"],
            y=aggregated_df["critic_cumulative_avg"],
            mode="lines",
            name="Critic Cumulative Benchmark (~92%)",
            line=dict(color="#d97706", width=2, dash="dash"),
            hovertemplate="<b>Critic Cumulative Avg</b>: %{y:.1f}/100<extra></extra>",
        ),
        row=1,
        col=1,
    )

    # C. Steam Player Monthly Positive %
    steam_points = aggregated_df[aggregated_df["player_reviews_count"] > 0]
    fig.add_trace(
        go.Scatter(
            x=steam_points["year_month"],
            y=steam_points["player_positive_pct"],
            mode="lines",
            name="Steam Player Positive % (Monthly)",
            line=dict(color="#3b82f6", width=1.5),
            opacity=0.6,
            hovertemplate="<b>Player Positive %%</b>: %{y:.1f}%%<br>Volume: %{customdata:,}<extra></extra>",
            customdata=steam_points["player_reviews_count"],
        ),
        row=1,
        col=1,
    )

    # D. Player 3-Month Rolling Average
    fig.add_trace(
        go.Scatter(
            x=steam_points["year_month"],
            y=steam_points["player_rolling_pct"],
            mode="lines",
            name="Player 3-Month Trend (Smoothed)",
            line=dict(color="#1d4ed8", width=3),
            hovertemplate="<b>Player 3-Mo Rolling Trend</b>: %{y:.1f}%%<extra></extra>",
        ),
        row=1,
        col=1,
    )

    # 2. Bottom Subplot: Monthly Volumes
    fig.add_trace(
        go.Bar(
            x=aggregated_df["year_month"],
            y=aggregated_df["player_reviews_count"],
            name="Player Reviews / Month",
            marker_color="#60a5fa",
            opacity=0.75,
            hovertemplate="<b>Steam Player Reviews</b>: %{y:,}<extra></extra>",
        ),
        row=2,
        col=1,
    )

    fig.add_trace(
        go.Bar(
            x=aggregated_df["year_month"],
            y=aggregated_df["critic_reviews_count"],
            name="Critic Reviews / Month",
            marker_color="#f59e0b",
            opacity=0.9,
            hovertemplate="<b>Critic Reviews</b>: %{y}<extra></extra>",
        ),
        row=2,
        col=1,
    )

    # 3. Add Key Milestone Event Annotations
    milestone_events = [
        ("2013-09", "Launch (PS3/360)", "#f59e0b"),
        ("2014-11", "Next-Gen Launch", "#f59e0b"),
        ("2015-04", "Steam PC Launch", "#10b981"),
        ("2017-06", "OpenIV Cease & Desist (19.3% Bomb)", "#ef4444"),
        ("2019-07", "Diamond Casino DLC", "#8b5cf6"),
        ("2020-05", "Epic Games Free Week (84.8k Surge)", "#06b6d4"),
        ("2022-03", "PS5/XSX Expanded Edition", "#f59e0b"),
        ("2023-12", "GTA VI Reveal Trailer", "#ec4899"),
    ]

    for ym, label, color in milestone_events:
        if ym in aggregated_df["year_month"].values:
            fig.add_vline(
                x=ym,
                line_width=1.5,
                line_dash="dot",
                line_color=color,
                row="all",
                col=1,
            )
            # Add annotation box on row 1
            fig.add_annotation(
                x=ym,
                y=35 if "Bomb" in label else 98,
                text=label,
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=1.2,
                arrowcolor=color,
                ax=0,
                ay=35 if "Bomb" in label else -30,
                font=dict(size=9, color="#ffffff"),
                bgcolor=color,
                borderpad=3,
                row=1,
                col=1,
            )

    # Layout styling
    fig.update_layout(
        title={
            "text": "<b>Grand Theft Auto V: Critics vs. Players Timeline (2013–2026)</b><br>"
                    "<span style='font-size: 13px; color: #64748b;'>"
                    "562,054 Cleaned Steam Player Reviews vs. 141 OpenCritic Professional Critic Reviews"
                    "</span>",
            "y": 0.98,
            "x": 0.5,
            "xanchor": "center",
            "yanchor": "top",
        },
        template="plotly_white",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        margin=dict(l=60, r=40, t=110, b=50),
        height=850,
    )

    fig.update_yaxes(title_text="<b>Rating Score (0–100)</b>", range=[10, 105], row=1, col=1)
    fig.update_yaxes(title_text="<b>Review Volume</b>", row=2, col=1)
    fig.update_xaxes(title_text="<b>Timeline (Year-Month)</b>", tickangle=-45, row=2, col=1)

    fig.write_html(str(output_path), include_plotlyjs=True, full_html=True)
    print(f"[Visualization] Interactive comparison graph generated at: {output_path}")
    return output_path


if __name__ == "__main__":
    plot_path = generate_comparison_plot()
    print(f"Chart saved: {plot_path}")
