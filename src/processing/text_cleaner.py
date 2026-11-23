"""Text cleaning and language verification utilities for reviews.

Handles:
- Stripping emojis, pictographs, symbols, and zero-width characters.
- Detecting mismatches between Steam declared language headers and actual review content.
- Filtering out spam, empty reviews, and ASCII art copypastas.
"""

import re
from typing import Optional, Tuple

# Comprehensive regex pattern covering Unicode emoji ranges, pictographs, dingbats, and variation selectors
EMOJI_PATTERN = re.compile(
    "[\U00010000-\U0010ffff]"      # Supplementary Multilingual Plane (modern emojis, pictographs, symbols)
    "|[\u200d\ufe0e\ufe0f\u200b-\u200f]" # Zero-width joiners, selectors, non-breaking spaces
    "|[\u2600-\u27bf]"             # Misc symbols & Dingbats (e.g., ⭐️, 🎮, ☕)
    "|[\u2b00-\u2bff]"             # Misc symbols and arrows
    "|[\u2300-\u23ff]"             # Misc technical symbols
    "|[\u2190-\u21ff]"             # Arrows
)

# Script detection regexes
CYRILLIC_REGEX = re.compile(r"[\u0400-\u04ff]")
CJK_REGEX = re.compile(r"[\u4e00-\u9fff]")
HANGUL_REGEX = re.compile(r"[\uac00-\ud7af]")
HIRAGANA_KATAKANA_REGEX = re.compile(r"[\u3040-\u30ff]")
LATIN_REGEX = re.compile(r"[a-zA-Z]")
ARABIC_REGEX = re.compile(r"[\u0600-\u06ff]")


def strip_emojis(text: Optional[str]) -> str:
    """Removes all emojis, pictographs, and special symbols from text.
    
    Also normalizes extra whitespace and cleans non-printable characters.
    """
    if text is None or not isinstance(text, str):
        return ""
    text_str = text.strip()
    if not text_str or text_str.lower() in ("nan", "none", "null"):
        return ""
    # Strip emojis and pictographs
    cleaned = EMOJI_PATTERN.sub("", text_str)
    # Collapse multiple whitespace characters/tabs into single space
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    # Normalize excessive newlines
    cleaned = re.sub(r"\n\s*\n+", "\n\n", cleaned)
    return cleaned.strip()


def is_language_match(text: str, declared_language: str) -> bool:
    """Checks whether review text matches the declared Steam language header.
    
    Returns:
        True if the text appears to match the declared language.
        False if there is a clear mismatch (e.g., Russian text filed under 'english').
    """
    if not text or not text.strip():
        return False

    decl = (declared_language or "").strip().lower()

    # Count character types in the text
    total_chars = len(text)
    cyrillic_count = len(CYRILLIC_REGEX.findall(text))
    cjk_count = len(CJK_REGEX.findall(text))
    hangul_count = len(HANGUL_REGEX.findall(text))
    kana_count = len(HIRAGANA_KATAKANA_REGEX.findall(text))
    latin_count = len(LATIN_REGEX.findall(text))

    # Review with almost no alphabetical/script characters (e.g. only numbers, dots, ASCII art)
    total_letters = cyrillic_count + cjk_count + hangul_count + kana_count + latin_count
    if total_letters < 2 and total_chars > 10:
        # Non-text or ASCII art copypasta
        return False

    # English check: Should be dominated by Latin characters, NOT Cyrillic, CJK, or Arabic
    if decl == "english":
        if cyrillic_count > 5 or cjk_count > 5 or hangul_count > 5:
            return False
        return latin_count > 0

    # Russian check: Should contain Cyrillic characters
    if decl in ("russian", "ukrainian"):
        if cyrillic_count > 0:
            return True
        # If pure Latin with zero Cyrillic, likely a mismatch
        if latin_count > 10 and cyrillic_count == 0:
            return False
        return True

    # Chinese check: Must contain Han (CJK) characters
    if decl in ("schinese", "tchinese"):
        if cjk_count > 0:
            return True
        if latin_count > 10 and cjk_count == 0:
            return False
        return True

    # Japanese check: Contains Kana or Kanji
    if decl == "japanese":
        if kana_count > 0 or cjk_count > 0:
            return True
        if latin_count > 10 and kana_count == 0:
            return False
        return True

    # Korean check: Contains Hangul
    if decl == "koreana":
        if hangul_count > 0:
            return True
        if latin_count > 10 and hangul_count == 0:
            return False
        return True

    # Latin-based European languages (Spanish, German, French, Italian, Portuguese, etc.)
    if decl in ("spanish", "latam", "german", "french", "italian", "portuguese", "brazilian", "polish"):
        # Should not be Cyrillic or CJK
        if cyrillic_count > 5 or cjk_count > 5 or hangul_count > 5:
            return False
        return latin_count > 0

    # Default to True for other languages if not strictly mismatched
    return True
