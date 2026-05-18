from datetime import datetime
from decimal import Decimal

from app.schemas.market_data import MarketCandleCreate
from app.market_data.mt5_client import MT5Client, to_utc_datetime


async def fetch_historical_candles(
    symbol: str,
    timeframe: str,
    start_time: datetime,
    end_time: datetime,
) -> list[MarketCandleCreate]:
    client = MT5Client()
    client.connect()
    try:
        rates = client.fetch_range(symbol, timeframe, start_time, end_time)
        return [_to_candle(symbol, timeframe, rate) for rate in rates]
    finally:
        client.shutdown()


async def fetch_latest_candles(
    symbol: str, timeframe: str, limit: int = 500
) -> list[MarketCandleCreate]:
    client = MT5Client()
    client.connect()
    try:
        rates = client.fetch_latest(symbol, timeframe, limit)
        return [_to_candle(symbol, timeframe, rate) for rate in rates]
    finally:
        client.shutdown()


def _to_candle(
    symbol: str, timeframe: str, rate: dict
) -> MarketCandleCreate:
    return MarketCandleCreate(
        symbol=symbol,
        timeframe=timeframe,
        open_time=to_utc_datetime(int(rate["time"])),
        open=Decimal(str(rate["open"])),
        high=Decimal(str(rate["high"])),
        low=Decimal(str(rate["low"])),
        close=Decimal(str(rate["close"])),
        volume=int(rate["tick_volume"]),
    )
