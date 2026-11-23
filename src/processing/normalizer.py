"""Score and timestamp normalization utilities.

Standardizes critic scores (stars, letter grades, fractions, percentages)
into a uniform 0–100 scale, and converts Unix/ISO timestamps into standard dates.
"""

from datetime import datetime
from typing import Optional, Union
import pandas as pd


def normalize_critic_score(
    raw_score: Union[str, int, float, None],
    format_name: Optional[str] = None,
) -> Optional[float]:
    """Convert heterogeneous critic review scores into a uniform 0.0 - 100.0 float.
    
    Handles:
        - None / NaN / No Verdict -> None
        - Direct numeric 0-100 (e.g., 92, 100, 70) -> 92.0, 100.0, 70.0
        - Fractions (e.g., "9.5/10" -> 95.0, "4/5" -> 80.0, "92/100" -> 92.0)
        - Letter grades (e.g., "A+" -> 100.0, "A-" -> 90.0, "B" -> 80.0)
        - Decimals on 0-10 scale (e.g., 9.5 -> 95.0)
        - "No Verdict" format handling where API sends score=0 -> returns None
    """
    if format_name and "no verdict" in str(format_name).lower():
        return None

    if raw_score is None:
        return None

    # Handle float / int numeric scores
    if isinstance(raw_score, (int, float)):
        if pd.isna(raw_score):
            return None
        val = float(raw_score)
        # If score is exactly 0 and format might be unrated/no verdict
        if val == 0.0:
            if format_name and "no verdict" in str(format_name).lower():
                return None
            # GTA V has no legitimate 0/100 critic reviews; treat 0 with no format as unrated
            if not format_name:
                return None
        if 0.0 <= val <= 100.0:
            return round(val, 1)
        return None

    score_str = str(raw_score).strip()
    if not score_str or score_str.lower() in ("none", "nan", "null", "no verdict", "unrated", "n/a"):
        return None

    # Handle fractions like "9.5/10", "4/5", "92/100"
    if "/" in score_str:
        try:
            parts = score_str.split("/")
            num = float(parts[0].strip())
            denom = float(parts[1].strip())
            if denom > 0:
                return round((num / denom) * 100.0, 1)
        except Exception:
            pass

    # Handle letter grades
    letter_grades = {
        "A+": 100.0, "A": 95.0, "A-": 90.0,
        "B+": 85.0, "B": 80.0, "B-": 75.0,
        "C+": 70.0, "C": 65.0, "C-": 60.0,
        "D+": 55.0, "D": 50.0, "D-": 45.0,
        "F": 30.0,
    }
    if score_str.upper() in letter_grades:
        return letter_grades[score_str.upper()]

    # Numeric strings
    try:
        val = float(score_str)
        if 0.0 < val <= 10.0:
            return round(val * 10.0, 1)
        elif 0.0 <= val <= 100.0:
            return round(val, 1)
    except Exception:
        pass

    return None


def format_review_date(raw_date: Union[int, float, str, datetime]) -> Optional[str]:
    """Standardize Unix timestamp, ISO string, or datetime to YYYY-MM-DD.
    
    Examples:
        - 1428969600 -> "2015-04-14"
        - "2022-03-21T00:00:00.000Z" -> "2022-03-21"
        - "2015-04-14" -> "2015-04-14"
    """
    if raw_date is None:
        return None

    if isinstance(raw_date, (int, float)):
        if pd.isna(raw_date) or raw_date <= 0:
            return None
        # Support millisecond vs second timestamps
        ts = raw_date / 1000.0 if raw_date > 1e11 else raw_date
        return datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d")

    if isinstance(raw_date, datetime):
        return raw_date.strftime("%Y-%m-%d")

    date_str = str(raw_date).strip()
    if not date_str or date_str.lower() in ("none", "nan", "null"):
        return None

    # Handle ISO formats
    try:
        dt = pd.to_datetime(date_str)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return None
