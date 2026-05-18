"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  BookOpen,
  LineChart,
  Loader2,
  Play,
  RefreshCw,
  Send,
  ShieldAlert,
  Square,
  TrendingUp,
  TrendingDown
} from "lucide-react";

import { useToast } from "../../../components/ToastProvider";
import {
  getCommandActivity,
  getCommandStatus,
  patchUiPreferences,
  sendCommandChat,
  sendQuickAction,
  type CommandStatus
} from "../../../services/commandCenter";
import { useTrades } from "../../../hooks/useTrades";
import { useAccounts } from "../../../hooks/useAccounts";

const SYMBOL_OPTIONS = ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY", "US30", "NAS100"];

function wsStatusUrl() {
  const base = process.env.NEXT_PUBLIC_WS_BASE_URL ?? "ws://localhost:8000";
  return `${base.replace(/\/$/, "")}/api/ws/status`;
}

export default function CommandCenterPage() {
  const qc = useQueryClient();
  const toast = useToast();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<{ role: "user" | "assistant"; text: string }[]>([]);
  const wsRef = useRef<WebSocket | null>(null);

  const statusQuery = useQuery({
    queryKey: ["command-center", "status"],
    queryFn: getCommandStatus,
    refetchInterval: 20_000
  });

  const activityQuery = useQuery({
    queryKey: ["command-center", "activity"],
    queryFn: () => getCommandActivity(50)
  });

  const tradesQuery = useTrades();
  const accountsQuery = useAccounts();

  const applyStatus = useCallback(
    (data: CommandStatus) => {
      qc.setQueryData(["command-center", "status"], data);
    },
    [qc]
  );

  useEffect(() => {
    const url = wsStatusUrl();
    const ws = new WebSocket(url);
    wsRef.current = ws;
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data as string);
        if (msg?.type === "command_status" && msg.data) {
          applyStatus(msg.data as CommandStatus);
        }
      } catch {
        /* ignore */
      }
    };
    ws.onerror = () => {
      /* silent */
    };
    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [applyStatus]);

  const chatMutation = useMutation({
    mutationFn: sendCommandChat,
    onSuccess: (res) => {
      toast.push({
        title: res.ok ? "Command executed" : "Command issue",
        description: res.message,
        tone: res.ok ? "success" : "error"
      });
      qc.invalidateQueries({ queryKey: ["command-center"] });
    },
    onError: (e: Error) => {
      toast.push({ title: "Request failed", description: e.message, tone: "error" });
    }
  });

  const quickMutation = useMutation({
    mutationFn: sendQuickAction,
    onSuccess: (res) => {
      toast.push({
        title: res.ok ? "Done" : "Notice",
        description: res.message,
        tone: res.ok ? "success" : "error"
      });
      qc.invalidateQueries({ queryKey: ["command-center"] });
    },
    onError: (e: Error) => {
      toast.push({ title: "Request failed", description: e.message, tone: "error" });
    }
  });

  const uiMutation = useMutation({
    mutationFn: patchUiPreferences,
    onSuccess: (data) => {
      applyStatus(data);
      toast.push({ title: "Preferences saved", tone: "success" });
    },
    onError: (e: Error) => {
      toast.push({ title: "Save failed", description: e.message, tone: "error" });
    }
  });

  const status = statusQuery.data;
  const trades = tradesQuery.data ?? [];
  const account = accountsQuery.data?.[0];

  const sendChat = () => {
    const text = input.trim();
    if (!text) return;
    setMessages((m) => [...m, { role: "user", text }]);
    setInput("");
    chatMutation.mutate(text, {
      onSuccess: (res) => {
        setMessages((m) => [...m, { role: "assistant", text: res.message }]);
      }
    });
  };

  const toggleSymbol = (sym: string) => {
    const cur = status?.selected_symbols?.length
      ? status.selected_symbols
      : [...SYMBOL_OPTIONS];
    const set = new Set(cur);
    if (set.has(sym)) set.delete(sym);
    else set.add(sym);
    const next = Array.from(set);
    if (next.length === 0) {
      toast.push({ title: "Select at least one symbol", tone: "error" });
      return;
    }
    uiMutation.mutate({ selected_symbols: next });
  };

  const modeChip = status?.operational_mode
    ? status.operational_mode.replace(/_/g, " ").toUpperCase()
    : "IDLE";

  const openTrades = trades.filter((t) => !t.closed_at);
  const closedTrades = trades.filter((t) => t.closed_at).slice(0, 10);

  const totalPnL = trades.reduce((sum, t) => sum + (t.pnl ?? 0), 0);
  const closedTradesPnL = closedTrades.reduce((sum, t) => sum + (t.pnl ?? 0), 0);

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8 lg:px-8">
      {/* Header */}
      <header className="space-y-2">
        <p className="text-xs uppercase tracking-[0.35em] text-ink/50">Command Center</p>
        <h1 className="font-serif text-3xl font-semibold text-ink md:text-4xl">
          AI Trading Assistant
        </h1>
        <p className="max-w-3xl text-sm text-ink/70">
          Real-time control of study cycles, backtesting, and trading execution. All progress
          and decisions visible in real time.
        </p>
      </header>

      {/* Bot Status Panel */}
      <section className="rounded-3xl border border-ink/10 bg-white/80 p-6">
        <h2 className="font-serif text-lg text-ink mb-4">Bot Status</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <StatBox
            label="Mode"
            value={modeChip}
            color={
              status?.operational_mode === "idle"
                ? "text-ink/60"
                : status?.operational_mode?.includes("trading")
                ? "text-ember"
                : "text-teal"
            }
          />
          <StatBox label="Progress" value={`${status?.workflow_progress ?? 0}%`} />
          <StatBox
            label="Kill Switch"
            value={status?.risk_kill_switch ? "ON" : "OFF"}
            color={status?.risk_kill_switch ? "text-ember" : "text-ink/60"}
          />
          <StatBox label="Execution" value={status?.execution_mode?.toUpperCase() ?? "—"} />
        </div>
        {status?.workflow_current_task && (
          <div className="mt-4 rounded-2xl border border-teal/20 bg-teal/5 p-3 text-sm text-ink">
            <span className="font-medium">Current Task:</span> {status.workflow_current_task}
          </div>
        )}
      </section>

      {/* Action Buttons */}
      <section className="rounded-3xl border border-ink/10 bg-white/80 p-6">
        <h2 className="font-serif text-lg text-ink mb-4">Actions</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          {(
            [
              ["Study Knowledge", () => quickMutation.mutate("start_study"), BookOpen],
              ["Demo Trading", () => quickMutation.mutate("start_demo_trading"), Play],
              ["Live Trading", () => quickMutation.mutate("start_live_trading"), LineChart],
              ["Run Backtest", () => quickMutation.mutate("run_backtest"), LineChart],
              ["Stop All", () => quickMutation.mutate("stop_all"), Square],
              ["Refresh", () => quickMutation.mutate("refresh_status"), RefreshCw]
            ] as const
          ).map(([label, fn, Icon]) => (
            <button
              key={label}
              type="button"
              onClick={() => fn()}
              disabled={quickMutation.isPending}
              className="flex flex-col items-center justify-center gap-2 rounded-2xl border border-ink/10 bg-white py-3 px-2 text-xs font-semibold text-ink shadow-sm transition hover:border-teal/40 hover:bg-teal/5 disabled:opacity-50"
            >
              <Icon className="h-4 w-4 text-teal" />
              {label}
            </button>
          ))}
        </div>
      </section>

      {/* Account Panel */}
      {account && (
        <section className="rounded-3xl border border-ink/10 bg-white/80 p-6">
          <h2 className="font-serif text-lg text-ink mb-4">Account Status</h2>
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <StatBox
              label="Balance"
              value={`$${(account.balance ?? 0).toFixed(2)}`}
              highlight
            />
            <StatBox label="Equity" value={`$${(account.equity ?? 0).toFixed(2)}`} highlight />
            <StatBox label="Daily PnL" value={`$${closedTradesPnL.toFixed(2)}`} />
            <StatBox label="Total PnL" value={`$${totalPnL.toFixed(2)}`} />
          </div>
        </section>
      )}

      {/* Open Positions */}
      {openTrades.length > 0 && (
        <section className="rounded-3xl border border-ink/10 bg-white/80 p-6">
          <h2 className="font-serif text-lg text-ink mb-4">Open Positions ({openTrades.length})</h2>
          <div className="space-y-3">
            {openTrades.map((trade) => (
              <div
                key={trade.id}
                className="flex items-center justify-between rounded-2xl border border-ink/10 bg-paper/60 p-4"
              >
                <div className="flex-1">
                  <p className="font-medium text-ink">
                    {trade.symbol} {trade.side.toUpperCase()}
                  </p>
                  <p className="text-xs text-ink/60">
                    Entry: {trade.entry_price?.toFixed(5)} · SL: {trade.stop_loss?.toFixed(5)} ·
                    TP: {trade.take_profit?.toFixed(5)}
                  </p>
                </div>
                <div className="text-right">
                  <p className={`font-semibold ${(trade.pnl ?? 0) >= 0 ? "text-teal" : "text-ember"}`}>
                    {(trade.pnl ?? 0) >= 0 ? "+" : ""}
                    {trade.pnl?.toFixed(2)}
                  </p>
                  <p className="text-xs text-ink/60">{trade.lots} lots</p>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Skill Progress */}
      <section className="rounded-3xl border border-ink/10 bg-white/80 p-6">
        <h2 className="font-serif text-lg text-ink mb-4">Skill Progress</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <ProgressBox
            label="Documents Studied"
            value={status?.knowledge_documents ?? 0}
            icon="📚"
          />
          <ProgressBox label="Strategies Learned" value={status?.strategies_available ?? 1} icon="🎯" />
          <ProgressBox label="Backtests Run" value={status?.trades_executed ?? 0} icon="📊" />
          <ProgressBox label="Win Rate" value={`${((status?.win_rate ?? 0) * 100).toFixed(1)}%`} icon="🏆" />
        </div>
      </section>

      {/* Activity Log */}
      <section className="rounded-3xl border border-ink/10 bg-white/80 p-6">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="h-5 w-5 text-teal" />
          <h2 className="font-serif text-lg text-ink">Live Activity Log</h2>
        </div>
        <div className="max-h-96 overflow-y-auto">
          <ul className="space-y-2">
            {activityQuery.isLoading && (
              <li className="text-sm text-ink/50 flex items-center gap-2">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading activity…
              </li>
            )}
            {activityQuery.data?.map((item) => (
              <li
                key={item.id}
                className="flex items-start gap-3 border-b border-ink/5 pb-2 text-sm last:border-0"
              >
                <span className="text-xs uppercase tracking-widest text-ink/45 min-w-fit">
                  {item.kind}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-ink truncate">{item.title}</p>
                  {item.subtitle && (
                    <p className="text-xs text-ink/60 truncate">{item.subtitle}</p>
                  )}
                  <p className="text-xs text-ink/40 mt-1">{item.created_at}</p>
                </div>
              </li>
            ))}
            {!activityQuery.isLoading && (activityQuery.data?.length ?? 0) === 0 && (
              <li className="text-sm text-ink/55">No activity yet.</li>
            )}
          </ul>
        </div>
      </section>

      {/* Recent Closed Trades */}
      {closedTrades.length > 0 && (
        <section className="rounded-3xl border border-ink/10 bg-white/80 p-6">
          <h2 className="font-serif text-lg text-ink mb-4">
            Latest Closed Trades ({closedTrades.length})
          </h2>
          <div className="space-y-3">
            {closedTrades.map((trade) => (
              <div
                key={trade.id}
                className="flex items-center justify-between rounded-2xl border border-ink/10 bg-paper/60 p-4"
              >
                <div className="flex-1">
                  <p className="font-medium text-ink">{trade.symbol}</p>
                  <p className="text-xs text-ink/60">
                    {trade.strategy_name ?? "—"} · Confidence: {trade.confidence ?? "—"}%
                  </p>
                </div>
                <div className="text-right">
                  <p
                    className={`font-semibold flex items-center gap-1 ${
                      (trade.pnl ?? 0) >= 0 ? "text-teal" : "text-ember"
                    }`}
                  >
                    {(trade.pnl ?? 0) >= 0 ? (
                      <TrendingUp className="h-4 w-4" />
                    ) : (
                      <TrendingDown className="h-4 w-4" />
                    )}
                    {(trade.pnl ?? 0) >= 0 ? "+" : ""}
                    {trade.pnl?.toFixed(2)}
                  </p>
                  <p className="text-xs text-ink/60">
                    {trade.opened_at ? new Date(trade.opened_at).toLocaleDateString() : "—"}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Settings Panel */}
      <section className="rounded-3xl border border-ink/10 bg-night p-6 text-mist">
        <h2 className="font-serif text-lg mb-4">Quick Settings</h2>
        <div className="grid gap-6 md:grid-cols-2">
          <div>
            <label className="text-xs uppercase tracking-[0.25em] text-mist/50">Account Type</label>
            <select
              className="mt-2 w-full rounded-xl border border-mist/20 bg-night/50 px-3 py-2 text-sm text-mist"
              value={status?.account_type_preference ?? "demo"}
              onChange={(e) =>
                uiMutation.mutate({
                  account_type_preference: e.target.value as "demo" | "live"
                })
              }
            >
              <option value="demo">Demo</option>
              <option value="live">Live</option>
            </select>
          </div>
          <div>
            <label className="text-xs uppercase tracking-[0.25em] text-mist/50">Trading Symbols</label>
            <div className="mt-2 flex flex-wrap gap-2">
              {SYMBOL_OPTIONS.map((sym) => {
                const active = status?.selected_symbols?.includes(sym) ?? false;
                return (
                  <button
                    key={sym}
                    type="button"
                    onClick={() => toggleSymbol(sym)}
                    className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                      active
                        ? "bg-ember text-mist"
                        : "bg-mist/10 text-mist/60 hover:bg-mist/20"
                    }`}
                  >
                    {sym}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
        <div className="mt-4 rounded-2xl border border-mist/15 bg-mist/5 p-4 text-xs leading-relaxed text-mist/80">
          <p className="flex items-center gap-2 font-medium text-mist">
            <ShieldAlert className="h-4 w-4 text-ember" />
            Risk Controls
          </p>
          <p className="mt-2">
            Kill switch: {status?.risk_kill_switch ? "ENABLED" : "disabled"} · Auto-trading:{" "}
            {status?.auto_trading_enabled ? "enabled" : "disabled"}
          </p>
        </div>
      </section>
    </div>
  );
}

function StatBox({
  label,
  value,
  color,
  highlight
}: {
  label: string;
  value: string | number;
  color?: string;
  highlight?: boolean;
}) {
  return (
    <div
      className={`rounded-2xl border p-4 ${
        highlight ? "border-teal/20 bg-teal/5" : "border-ink/10 bg-paper/60"
      }`}
    >
      <p className="text-xs uppercase tracking-[0.2em] text-ink/45">{label}</p>
      <p className={`mt-2 font-serif text-2xl ${color ?? "text-ink"}`}>{value}</p>
    </div>
  );
}

function ProgressBox({ label, value, icon }: { label: string; value: string | number; icon: string }) {
  return (
    <div className="rounded-2xl border border-ink/10 bg-paper/60 p-4">
      <div className="text-2xl mb-2">{icon}</div>
      <p className="text-xs uppercase tracking-[0.2em] text-ink/45">{label}</p>
      <p className="mt-2 font-serif text-2xl text-ink">{value}</p>
    </div>
  );
}
