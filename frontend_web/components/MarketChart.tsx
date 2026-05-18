"use client";

import { useEffect, useMemo, useRef } from "react";
import {
  createChart,
  type CandlestickData,
  type IChartApi,
  type ISeriesApi
} from "lightweight-charts";

import type { MarketCandle } from "../types/api";

const fallbackData: CandlestickData[] = [
  { time: "2024-05-01", open: 2324, high: 2340, low: 2312, close: 2331 },
  { time: "2024-05-02", open: 2331, high: 2358, low: 2320, close: 2350 },
  { time: "2024-05-03", open: 2350, high: 2368, low: 2338, close: 2344 },
  { time: "2024-05-06", open: 2344, high: 2360, low: 2330, close: 2356 },
  { time: "2024-05-07", open: 2356, high: 2384, low: 2350, close: 2372 },
  { time: "2024-05-08", open: 2372, high: 2388, low: 2362, close: 2379 },
  { time: "2024-05-09", open: 2379, high: 2396, low: 2368, close: 2388 }
];

type MarketChartProps = {
  candles?: MarketCandle[];
};

export default function MarketChart({ candles }: MarketChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);

  const seriesData = useMemo(() => {
    if (!candles || candles.length === 0) {
      return fallbackData;
    }

    return candles
      .map((candle) => ({
        time: candle.open_time.slice(0, 10),
        open: Number(candle.open),
        high: Number(candle.high),
        low: Number(candle.low),
        close: Number(candle.close)
      }))
      .sort((a, b) => a.time.localeCompare(b.time));
  }, [candles]);

  useEffect(() => {
    if (!containerRef.current) {
      return;
    }

    const chart = createChart(containerRef.current, {
      height: 280,
      layout: {
        background: { color: "transparent" },
        textColor: "#111827"
      },
      grid: {
        vertLines: { color: "rgba(17, 24, 39, 0.06)" },
        horzLines: { color: "rgba(17, 24, 39, 0.06)" }
      },
      rightPriceScale: {
        borderVisible: false
      },
      timeScale: {
        borderVisible: false
      }
    });

    chartRef.current = chart;
    const series = chart.addCandlestickSeries({
      upColor: "#2a9d8f",
      downColor: "#e86b4f",
      borderVisible: false,
      wickUpColor: "#2a9d8f",
      wickDownColor: "#e86b4f"
    });
    seriesRef.current = series;
    series.setData(seriesData);

    const resizeObserver = new ResizeObserver(() => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    });

    resizeObserver.observe(containerRef.current);

    return () => {
      resizeObserver.disconnect();
      chart.remove();
    };
  }, []);

  useEffect(() => {
    if (seriesRef.current) {
      seriesRef.current.setData(seriesData);
    }
  }, [seriesData]);

  return <div ref={containerRef} className="h-[280px] w-full" />;
}
