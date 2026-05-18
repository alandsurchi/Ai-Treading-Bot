import { apiFetch } from "../lib/api";
import type { MarketCandle } from "../types/api";

export type CandlesQuery = {
  symbol: string;
  timeframe: string;
  limit?: number;
};

export function getCandles({ symbol, timeframe, limit = 120 }: CandlesQuery) {
  const params = new URLSearchParams({
    symbol,
    timeframe,
    limit: limit.toString()
  });

  return apiFetch<MarketCandle[]>(`/api/market-data/candles?${params}`);
}
