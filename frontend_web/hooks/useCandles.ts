import { useQuery } from "@tanstack/react-query";

import { getCandles } from "../services/marketData";

export function useCandles(symbol: string, timeframe: string, limit = 120) {
  return useQuery({
    queryKey: ["candles", symbol, timeframe, limit],
    queryFn: () => getCandles({ symbol, timeframe, limit }),
    enabled: Boolean(symbol && timeframe)
  });
}
