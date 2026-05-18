"use client";

import { useMemo, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import AnalyticsChart from "../../../components/AnalyticsChart";
import IngestionPanel from "../../../components/IngestionPanel";
import JournalRow from "../../../components/JournalRow";
import MarketChart from "../../../components/MarketChart";
import MetricTile from "../../../components/MetricTile";
import SignalList from "../../../components/SignalList";
import TradeTicket from "../../../components/TradeTicket";
import { useMarketStream } from "../../../hooks/useMarketStream";
import { useAccounts } from "../../../hooks/useAccounts";
import { useCandles } from "../../../hooks/useCandles";
import { useSignals } from "../../../hooks/useSignals";
import { useTrades } from "../../../hooks/useTrades";
import { useCommandCenter } from "../../../hooks/useCommandCenter";
import { apiFetch } from "../../../lib/api";
import type { Trade } from "../../../types/api";

const formatCurrency = (value: number) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2
  }).format(value);

const buildPerformanceSeries = (trades: Trade[]) => {
  const bucket: Record<string, number> = {};
  trades.forEach((trade) => {
    if (!trade.closed_at || trade.pnl === null) return;
    const day = new Date(trade.closed_at).toLocaleDateString("en-US", { weekday: "short" });
    bucket[day] = (bucket[day] ?? 0) + Number(trade.pnl);
  });
  return Object.entries(bucket).map(([name, value]) => ({ name, value }));
};

const streamStatusStyles: Record<string, string> = {
  open: "text-emerald-300",
  connecting: "text-amber-300",
  closed: "text-rose-300",
  error: "text-rose-300"
};

type BotMode = "idle" | "demo_trading" | "live_trading" | "studying";

const MODE_LABELS: Record<BotMode, string> = {
  idle: "Idle",
  demo_trading: "Demo Trading",
  live_trading: "Live Trading",
  studying: "Studying"
};

const MODE_COLORS: Record<BotMode, string> = {
  idle: "bg-ink/10 text-ink/60",
  demo_trading: "bg-emerald-500/20 text-emerald-400",
  live_trading: "bg-ember/20 text-ember",
  studying: "bg-amber-500/20 text-amber-400"
};

export default function OverviewPage() {
  const qc = useQueryClient();
  const stream = useMarketStream();
  const accountsQuery = useAccounts();
  const tradesQuery = useTrades();
  const candlesQuery = useCandles("XAUUSD", "H1", 120);
  const signalsQuery = useSignals();
  const ccQuery = useCommandCenter();

  const trades = tradesQuery.data ?? [];
  const accounts = accountsQuery.data ?? [];
  const candles = candlesQuery.data ?? [];
  const liveSignals = signalsQuery.data ?? [];
  const cc = ccQuery.data;

  const currentMode = (cc?.operational_mode ?? "idle") as BotMode;
  const [actionFeedback, setActionFeedback] = useState<string | null>(null);

  const signalCards = liveSignals.slice(0, 6).map((item) => ({
    pair: item.symbol,
    bias: item.bias,
    confidence: item.confidence
  }));

  const dailyPnl = useMemo(() => {
    const today = new Date().toDateString();
    return trades.reduce((sum, trade) => {
      if (!trade.closed_at || trade.pnl === null) return sum;
      const closedDay = new Date(trade.closed_at).toDateString();
      if (closedDay !== today) return sum;
      return sum + Number(trade.pnl);
    }, 0);
  }, [trades]);

  const totalPnl = useMemo(() => {
    return trades.reduce((sum, trade) => {
      if (trade.pnl === null) return sum;
      return sum + Number(trade.pnl);
    }, 0);
  }, [trades]);

  const stats = useMemo(() => {
    const hasTrades = trades.length > 0;
    const primaryAccount = accounts[0];
    const accountInfo = stream.lastMessage?.account;
    const mt5Balance = accountInfo?.balance ?? cc?.balance_estimate;
    const mt5Equity = accountInfo?.equity ?? cc?.equity_estimate;
    const openPositionsCount = stream.lastMessage?.positions?.length ?? cc?.trades_executed ?? 0;

    return [
      {
        label: "Total P&L",
        value: hasTrades ? formatCurrency(totalPnl) : "--",
        delta: hasTrades ? `${trades.length} trades` : "awaiting trades"
      },
      {
        label: "Daily P&L",
        value: hasTrades ? formatCurrency(dailyPnl) : "--",
        delta: hasTrades ? "today" : "start the bot"
      },
      {
        label: "Live Balance",
        value: mt5Balance ? formatCurrency(mt5Balance) : (primaryAccount?.name ?? "--"),
        delta: mt5Equity ? `Equity: ${formatCurrency(mt5Equity)}` : "MT5 connected"
      },
      {
        label: "Open Positions",
        value: openPositionsCount.toString(),
        delta: "live from MT5"
      }
    ];
  }, [accounts, dailyPnl, totalPnl, trades, stream.lastMessage, cc]);

  const performanceSeries = useMemo(() => buildPerformanceSeries(trades), [trades]);

  // Quick action mutation
  const actionMutation = useMutation({
    mutationFn: async (action: string) => {
      return apiFetch<{ ok: boolean; message: string }>("/api/command-center/quick-action", {
        method: "POST",
        body: JSON.stringify({ action }),
      });
    },
    onSuccess: (data, action) => {
      setActionFeedback(data.message);
      qc.invalidateQueries({ queryKey: ["command-center"] });
      qc.invalidateQueries({ queryKey: ["signals"] });
      qc.invalidateQueries({ queryKey: ["trades"] });
      setTimeout(() => setActionFeedback(null), 5000);
    },
    onError: (e: Error) => {
      setActionFeedback(`Error: ${e.message}`);
      setTimeout(() => setActionFeedback(null), 5000);
    }
  });

  const isPending = actionMutation.isPending;
  const isRunning = currentMode !== "idle";

  const apiError = accountsQuery.error || tradesQuery.error || candlesQuery.error || signalsQuery.error;

  return (
    <>
      {/* ═══ BOT CONTROL PANEL ═══ */}
      <section className="mx-auto w-full max-w-6xl px-6 pt-6 pb-4">
        <div className="rounded-3xl border border-ink/10 bg-night p-6 text-mist shadow-[0_30px_80px_rgba(17,24,39,0.4)]">
          <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.4em] text-mist/50">Apex AI Bot</p>
              <h2 className="mt-1 text-2xl font-semibold text-mist">
                Trading Command Center
              </h2>
              <div className="mt-2 flex items-center gap-3">
                <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${MODE_COLORS[currentMode]}`}>
                  {isRunning && (
                    <span className="relative flex h-2 w-2">
                      <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-current opacity-75" />
                      <span className="relative inline-flex h-2 w-2 rounded-full bg-current" />
                    </span>
                  )}
                  {MODE_LABELS[currentMode]}
                </span>
                {cc?.last_command && (
                  <span className="text-xs text-mist/40 truncate max-w-xs">{cc.last_command}</span>
                )}
              </div>
            </div>

            {/* ACTION BUTTONS */}
            <div className="flex flex-wrap gap-3">
              <button
                id="btn-demo-trading"
                onClick={() => actionMutation.mutate("start_demo_trading")}
                disabled={isPending}
                className={`flex items-center gap-2 rounded-2xl px-5 py-3 text-sm font-semibold transition-all shadow-lg
                  ${currentMode === "demo_trading"
                    ? "bg-emerald-500 text-white shadow-emerald-500/30 ring-2 ring-emerald-400"
                    : "bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-600/30"
                  } disabled:opacity-50`}
              >
                <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clipRule="evenodd" />
                </svg>
                {currentMode === "demo_trading" ? "▶ Running Demo" : "Start Demo Trading"}
              </button>

              <button
                id="btn-study"
                onClick={() => actionMutation.mutate("start_study")}
                disabled={isPending}
                className={`flex items-center gap-2 rounded-2xl px-5 py-3 text-sm font-semibold transition-all shadow-lg
                  ${currentMode === "studying"
                    ? "bg-amber-500 text-white shadow-amber-500/30 ring-2 ring-amber-400"
                    : "bg-white/10 hover:bg-white/20 text-mist border border-white/10"
                  } disabled:opacity-50`}
              >
                <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M9 4.804A7.968 7.968 0 005.5 4c-1.255 0-2.443.29-3.5.804v10A7.969 7.969 0 015.5 14c1.669 0 3.218.51 4.5 1.385A7.962 7.962 0 0114.5 14c1.255 0 2.443.29 3.5.804v-10A7.968 7.968 0 0014.5 4c-1.255 0-2.443.29-3.5.804V12a1 1 0 11-2 0V4.804z" />
                </svg>
                {currentMode === "studying" ? "▶ Studying..." : "Start Study"}
              </button>

              <button
                id="btn-run-cycle"
                onClick={() => actionMutation.mutate("start_demo_trading")}
                disabled={isPending}
                title="Run one full evaluation cycle right now"
                className="flex items-center gap-2 rounded-2xl bg-ember px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-ember/30 transition hover:bg-ember/90 disabled:opacity-50"
              >
                {isPending ? (
                  <svg className="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                ) : (
                  <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M4 2a1 1 0 011 1v2.101a7.002 7.002 0 0111.601 2.566 1 1 0 11-1.885.666A5.002 5.002 0 005.999 7H9a1 1 0 010 2H4a1 1 0 01-1-1V3a1 1 0 011-1zm.008 9.057a1 1 0 011.276.61A5.002 5.002 0 0014.001 13H11a1 1 0 110-2h5a1 1 0 011 1v5a1 1 0 11-2 0v-2.101a7.002 7.002 0 01-11.601-2.566 1 1 0 01.61-1.276z" clipRule="evenodd" />
                  </svg>
                )}
                Run Now
              </button>

              {isRunning && (
                <button
                  id="btn-stop"
                  onClick={() => actionMutation.mutate("stop_all")}
                  disabled={isPending}
                  className="flex items-center gap-2 rounded-2xl bg-rose-600 hover:bg-rose-500 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-rose-600/30 transition disabled:opacity-50"
                >
                  <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 001 1h4a1 1 0 001-1V8a1 1 0 00-1-1H8z" clipRule="evenodd" />
                  </svg>
                  Stop All
                </button>
              )}
            </div>
          </div>

          {/* FEEDBACK BAR */}
          {actionFeedback && (
            <div className="mt-4 rounded-2xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
              {actionFeedback}
            </div>
          )}

          {/* BOT STATS ROW */}
          <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4 border-t border-white/10 pt-5">
            {[
              { label: "Signals Generated", value: cc?.signals_generated ?? "--" },
              { label: "Trades Executed", value: cc?.trades_executed ?? "--" },
              { label: "Win Rate", value: cc?.win_rate != null ? `${(cc.win_rate * 100).toFixed(0)}%` : "--" },
              { label: "Kill Switch", value: cc?.risk_kill_switch ? "ON" : "OFF", danger: cc?.risk_kill_switch },
            ].map((s) => (
              <div key={s.label} className="rounded-2xl bg-white/5 p-3 text-center">
                <p className="text-xs text-mist/50 uppercase tracking-widest">{s.label}</p>
                <p className={`mt-1 text-xl font-bold ${s.danger ? "text-rose-400" : "text-mist"}`}>{String(s.value)}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ═══ SIGNALS + METRICS ═══ */}
      <section className="mx-auto grid w-full max-w-6xl gap-12 px-6 pb-16 pt-4 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="space-y-6">
          <div className="animate-reveal space-y-5" style={{ animationDelay: "40ms" }}>
            <h1 className="text-3xl font-semibold leading-tight text-ink md:text-4xl">
              Precision signals, disciplined risk, and a living knowledge engine.
            </h1>
            <p className="max-w-2xl text-sm text-ink/70">
              Apex AI synthesizes market structure, strategy guidance, and live execution
              into a single command surface. Every decision is explainable.
            </p>
            {apiError && (
              <div className="rounded-2xl border border-ember/30 bg-ember/10 p-4 text-xs text-ink/70">
                Live data is locked. Set NEXT_PUBLIC_API_TOKEN in frontend_web/.env.local.
              </div>
            )}
          </div>

          <div className="animate-reveal grid gap-4 md:grid-cols-2" style={{ animationDelay: "200ms" }}>
            {stats.map((stat) => (
              <MetricTile key={stat.label} {...stat} />
            ))}
          </div>
        </div>

        <div className="space-y-6">
          <div
            className="animate-reveal rounded-3xl border border-night/10 bg-night p-6 text-mist shadow-[0_30px_60px_rgba(17,24,39,0.3)]"
            style={{ animationDelay: "100ms" }}
          >
            <div className="flex items-center justify-between">
              <p className="text-xs uppercase tracking-[0.3em] text-mist/60">Live Signals</p>
              <span className="rounded-full bg-emerald-400/20 px-3 py-1 text-xs text-emerald-300">
                {liveSignals.length > 0 ? `${liveSignals.length} signals` : "Live"}
              </span>
            </div>
            {signalCards.length > 0 ? (
              <SignalList signals={signalCards} />
            ) : (
              <div className="mt-6 space-y-3">
                <p className="text-center text-sm text-mist/40 py-8">
                  No signals yet. Click <strong>Start Demo Trading</strong> or <strong>Run Now</strong> above.
                </p>
              </div>
            )}
            <div className="mt-4 rounded-2xl border border-mist/10 bg-white/5 p-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="uppercase tracking-[0.3em] text-mist/50">Stream</span>
                <span className={streamStatusStyles[stream.status] ?? "text-mist/60"}>
                  {stream.status}
                </span>
              </div>
              <p className="mt-2 text-mist/60">
                Last ping: {stream.lastMessage?.timestamp ?? "--"}
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* ═══ CHARTS + JOURNAL ═══ */}
      <section className="mx-auto w-full max-w-6xl px-6 pb-16">
        <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="rounded-3xl border border-ink/10 bg-white/70 p-6">
            <div className="flex items-center justify-between">
              <p className="text-xs uppercase tracking-[0.3em] text-ink/50">XAUUSD Pulse</p>
              <span className="text-xs text-ink/60">H1</span>
            </div>
            <div className="mt-6">
              <MarketChart candles={candles} />
            </div>
          </div>

          <div className="space-y-6">
            <div className="rounded-3xl border border-ink/10 bg-white/80 p-6">
              <div className="flex items-center justify-between">
                <p className="text-xs uppercase tracking-[0.3em] text-ink/50">Weekly Expectancy</p>
                <span className="text-xs text-ink/60">P&L</span>
              </div>
              <div className="mt-6">
                <AnalyticsChart data={performanceSeries} />
              </div>
            </div>
            <IngestionPanel />
            <TradeTicket accounts={accounts} />
          </div>
        </div>
      </section>

      {/* ═══ STRATEGY + JOURNAL ═══ */}
      <section className="mx-auto w-full max-w-6xl px-6 pb-20">
        <div className="grid gap-6 lg:grid-cols-[1fr_1.1fr]">
          <div className="rounded-3xl border border-ink/10 bg-white/70 p-6">
            <p className="text-xs uppercase tracking-[0.3em] text-ink/50">Strategy Status</p>
            <div className="mt-6 space-y-4 text-sm text-ink/70">
              <div className="flex items-center justify-between">
                <span>Knowledge docs</span>
                <span className="text-ink font-semibold">{cc?.knowledge_documents ?? "--"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Strategies available</span>
                <span className="text-ink font-semibold">{cc?.strategies_available ?? "--"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Execution mode</span>
                <span className="text-ink font-semibold capitalize">{cc?.execution_mode ?? "--"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Auto trading</span>
                <span className={`font-semibold ${cc?.auto_trading_enabled ? "text-emerald-600" : "text-rose-500"}`}>
                  {cc?.auto_trading_enabled ? "Enabled" : "Disabled"}
                </span>
              </div>
            </div>
          </div>

          <div className="rounded-3xl border border-ink/10 bg-white/80 p-6">
            <p className="text-xs uppercase tracking-[0.3em] text-ink/50">Journal Snapshot</p>
            <div className="mt-6 space-y-4 text-sm">
              {trades.length === 0 ? (
                <div className="text-center py-6">
                  <p className="text-ink/40 text-sm">No trades yet</p>
                  <p className="text-ink/30 text-xs mt-1">Press &ldquo;Start Demo Trading&rdquo; above to begin</p>
                </div>
              ) : (
                trades.slice(0, 4).map((trade) => (
                  <JournalRow
                    key={trade.id}
                    title={`${trade.symbol} ${trade.side.toUpperCase()}`}
                    subtitle={`${new Date(trade.opened_at).toLocaleString()} · ${trade.execution_mode ?? "demo"}`}
                    result={trade.pnl === null ? "open" : `${Number(trade.pnl).toFixed(2)}`}
                    tone={trade.pnl === null ? "positive" : Number(trade.pnl) >= 0 ? "positive" : "negative"}
                  />
                ))
              )}
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
