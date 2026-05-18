"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { useBacktests } from "../../../hooks/useBacktests";
import { runBacktest } from "../../../services/backtests";

export default function BacktestsPage() {
  const queryClient = useQueryClient();
  const backtestsQuery = useBacktests();
  const [symbol, setSymbol] = useState("XAUUSD");
  const [timeframe, setTimeframe] = useState("H1");
  const [limit, setLimit] = useState(2000);

  const runMutation = useMutation({
    mutationFn: () => runBacktest({ symbol, timeframe, limit }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["backtests"] });
    }
  });

  const runs = backtestsQuery.data ?? [];

  return (
    <section className="mx-auto grid w-full max-w-6xl gap-8 px-6 pb-20 pt-6 lg:grid-cols-[1.1fr_0.9fr]">
      <div className="rounded-3xl border border-ink/10 bg-white/80 p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-ink/50">Backtests</p>
        <h1 className="mt-4 text-3xl font-semibold text-ink">
          Evaluate strategies on history.
        </h1>
        <p className="mt-3 text-sm text-ink/70">
          Run the MA/RSI strategy across stored candles to track performance.
        </p>

        <div className="mt-6 space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <input
              value={symbol}
              onChange={(event) => setSymbol(event.target.value)}
              className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
            />
            <input
              value={timeframe}
              onChange={(event) => setTimeframe(event.target.value)}
              className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
            />
          </div>
          <input
            type="number"
            value={limit}
            onChange={(event) => setLimit(Number(event.target.value))}
            className="w-full rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm"
          />
          <button
            onClick={() => runMutation.mutate()}
            className="rounded-full bg-night px-6 py-3 text-sm text-mist"
            disabled={runMutation.isPending}
          >
            {runMutation.isPending ? "Running..." : "Run backtest"}
          </button>
          {runMutation.isError && (
            <div className="rounded-2xl border border-ember/30 bg-ember/10 p-3 text-xs text-ink/70">
              {(runMutation.error as Error).message}
            </div>
          )}
        </div>
      </div>

      <div className="rounded-3xl border border-night/10 bg-night p-6 text-mist">
        <p className="text-xs uppercase tracking-[0.3em] text-mist/60">
          Recent Runs
        </p>
        <div className="mt-5 space-y-4 text-sm">
          {runs.map((run) => (
            <div
              key={run.id}
              className="rounded-2xl border border-mist/10 bg-white/5 p-4"
            >
              <p className="text-xs uppercase tracking-[0.3em] text-mist/50">
                {run.symbol} {run.timeframe}
              </p>
              <p className="mt-2 text-sm font-semibold text-white">
                {run.summary ?? run.status}
              </p>
              <p className="mt-2 text-xs text-mist/60">
                Win rate {Math.round((run.metrics?.win_rate ?? 0) * 100)}% | Trades {run.metrics?.trade_count ?? 0}
              </p>
            </div>
          ))}
          {runs.length === 0 && (
            <p className="text-xs text-mist/60">No backtests yet.</p>
          )}
        </div>
      </div>
    </section>
  );
}
