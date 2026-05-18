"use client";

import { useMutation } from "@tanstack/react-query";
import { useState } from "react";

import { ingestHistorical } from "../services/ingestion";
import { useToast } from "./ToastProvider";

const TIMEFRAMES = ["M5", "M15", "H1", "H4"];

export default function IngestionPanel() {
  const { push } = useToast();
  const [symbol, setSymbol] = useState("XAUUSD");
  const [timeframe, setTimeframe] = useState("H1");
  const [days, setDays] = useState(7);

  const mutation = useMutation({
    mutationFn: ingestHistorical,
    onSuccess: (data) => {
      push({
        title: "Ingestion complete",
        description: `${data.symbol} ${data.timeframe} updated (${data.upserted} candles)`,
        tone: "success"
      });
    },
    onError: (error: Error) => {
      push({
        title: "Ingestion failed",
        description: error.message,
        tone: "error"
      });
    }
  });

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const end = new Date();
    const start = new Date();
    start.setDate(end.getDate() - days);

    mutation.mutate({
      symbol: symbol.toUpperCase(),
      timeframe,
      start_time: start.toISOString(),
      end_time: end.toISOString()
    });
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-3xl border border-ink/10 bg-white/80 p-6"
    >
      <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
        MT5 Ingestion
      </p>
      <p className="mt-2 text-sm text-ink/70">
        Pull historical candles from the MT5 terminal and sync to PostgreSQL.
      </p>

      <div className="mt-5 grid gap-4">
        <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
          Symbol
          <input
            value={symbol}
            onChange={(event) => setSymbol(event.target.value)}
            className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
          />
        </label>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Timeframe
            <select
              value={timeframe}
              onChange={(event) => setTimeframe(event.target.value)}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            >
              {TIMEFRAMES.map((frame) => (
                <option key={frame} value={frame}>
                  {frame}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Lookback (days)
            <input
              type="number"
              min={1}
              max={60}
              value={days}
              onChange={(event) => setDays(Number(event.target.value))}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
          </label>
        </div>
      </div>

      <button
        type="submit"
        disabled={mutation.isPending}
        className="mt-6 w-full rounded-full bg-night px-6 py-3 text-sm font-semibold text-mist shadow-lg disabled:cursor-not-allowed disabled:bg-night/70"
      >
        {mutation.isPending ? "Syncing MT5..." : "Sync MT5 data"}
      </button>
    </form>
  );
}
