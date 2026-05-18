from __future__ import annotations

import re

FLOAT_PATTERN = r"([0-9]+(?:\.[0-9]+)?)"


def _find_float(pattern: str, text: str) -> float | None:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    if not match:
        return None
    return float(match.group(1))


def _find_all_floats(pattern: str, text: str) -> list[float]:
    matches = re.findall(pattern, text, flags=re.IGNORECASE)
    return [float(value) for value in matches]


def analyze_chart_text(text: str) -> dict:
    normalized = text.lower()

    entry = _find_float(rf"(?:entry|buy|sell)\s*[:=]?\s*{FLOAT_PATTERN}", normalized)
    stop_loss = _find_float(rf"(?:stop loss|sl)\s*[:=]?\s*{FLOAT_PATTERN}", normalized)
    take_profit = _find_float(
        rf"(?:take profit|tp)\s*[:=]?\s*{FLOAT_PATTERN}", normalized
    )

    support_levels = _find_all_floats(rf"support\s*[:=]?\s*{FLOAT_PATTERN}", normalized)
    resistance_levels = _find_all_floats(
        rf"resistance\s*[:=]?\s*{FLOAT_PATTERN}", normalized
    )

    trend = None
    if "bull" in normalized or "uptrend" in normalized:
        trend = "bullish"
    if "bear" in normalized or "downtrend" in normalized:
        trend = "bearish"

    outcome = None
    if "win" in normalized or "tp hit" in normalized:
        outcome = "win"
    if "loss" in normalized or "sl hit" in normalized:
        outcome = "loss"

    return {
        "trend": trend,
        "support_levels": support_levels,
        "resistance_levels": resistance_levels,
        "entry": entry,
        "stop_loss": stop_loss,
        "take_profit": take_profit,
        "outcome": outcome,
        "raw_text": text,
    }
