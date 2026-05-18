ALLOWED_TIMEFRAMES = {"M5", "M15", "M30", "H1", "H4"}


def normalize_timeframe(value: str) -> str:
    timeframe = value.strip().upper()
    if timeframe == "30M":
        timeframe = "M30"
    if timeframe not in ALLOWED_TIMEFRAMES:
        allowed = ", ".join(sorted(ALLOWED_TIMEFRAMES))
        raise ValueError(f"Unsupported timeframe '{value}'. Allowed: {allowed}.")
    return timeframe
