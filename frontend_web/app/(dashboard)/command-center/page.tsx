"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Brain,
  Loader2,
  MessageSquare,
  RefreshCw,
  Send,
  ShieldAlert,
  Square,
  Sparkles,
  TrendingDown,
  TrendingUp,
  Play
} from "lucide-react";

import { useAccounts } from "../../../hooks/useAccounts";
import { useTrades } from "../../../hooks/useTrades";
import { useToast } from "../../../components/ToastProvider";
import {
  getCommandActivity,
  getCommandStatus,
  patchUiPreferences,
  sendCommandChat,
  sendQuickAction,
  type CommandStatus,
  type ActivityItem
} from "../../../services/commandCenter";

type ChatMessage = {
  role: "user" | "assistant";
  text: string;
};

const QUICK_PROMPTS = [
  "Start studying the knowledge folder",
  "Backtest the best strategy",
  "Start demo trading on EURUSD and XAUUSD",
  "Why did you open this trade?",
  "What did you learn today?",
  "What is your best strategy?"
];

const SYMBOL_OPTIONS = ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY", "US30", "NAS100"];

function wsStatusUrl() {
  const base = process.env.NEXT_PUBLIC_WS_BASE_URL ?? "ws://localhost:8000";
  return `${base.replace(/\/$/, "")}/api/ws/status`;
}

function formatMoney(value: number | null | undefined) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2
  }).format(value);
}

function formatNumber(value: number | null | undefined, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return Number(value).toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits
  });
}

function modeLabel(mode?: string | null) {
  if (!mode) return "Idle";
  return mode
    .replace(/_/g, " ")
    .split(" ")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export default function CommandCenterPage() {
  const qc = useQueryClient();
  const toast = useToast();
  const wsRef = useRef<WebSocket | null>(null);
  const [chatInput, setChatInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      text: "I am ready. Ask me to study, backtest, demo trade, or live trade."
    }
  ]);

  const statusQuery = useQuery({
    queryKey: ["command-center", "status"],
    queryFn: getCommandStatus,
    refetchInterval: 15_000
  });

  const activityQuery = useQuery({
    queryKey: ["command-center", "activity"],
    queryFn: () => getCommandActivity(50),
    refetchInterval: 20_000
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
    const ws = new WebSocket(wsStatusUrl());
    wsRef.current = ws;
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data as string);
        if (msg?.data && (msg.type === "command_status" || msg.type === "workflow_progress")) {
          applyStatus(msg.data as CommandStatus);
          qc.invalidateQueries({ queryKey: ["command-center", "activity"] });
        }
      } catch {
        // ignore parse errors
      }
    };
    ws.onerror = () => {
      // silent retry handled by reconnect on next render refresh
    };
    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [applyStatus, qc]);

  const status = statusQuery.data;
  const activity = activityQuery.data ?? [];
  const trades = tradesQuery.data ?? [];
  const account = accountsQuery.data?.[0];

  const openTrades = useMemo(() => trades.filter((trade) => !trade.closed_at), [trades]);
  const closedTrades = useMemo(() => trades.filter((trade) => trade.closed_at), [trades]);

  const totalPnl = useMemo(
    () => trades.reduce((sum, trade) => sum + Number(trade.pnl ?? 0), 0),
    [trades]
  );
  const totalTrades = trades.length;
  const dailyPnl = useMemo(() => {
    const today = new Date();
    return closedTrades.reduce((sum, trade) => {
      const closedAt = trade.closed_at ? new Date(trade.closed_at) : null;
      if (!closedAt) return sum;
      const sameDay =
        closedAt.getFullYear() === today.getFullYear() &&
        closedAt.getMonth() === today.getMonth() &&
        closedAt.getDate() === today.getDate();
      return sameDay ? sum + Number(trade.pnl ?? 0) : sum;
    }, 0);
  }, [closedTrades]);

  const mode = modeLabel(status?.operational_mode);
  const currentStep = status?.workflow_current_task ?? status?.last_command ?? "Waiting for the next task.";

  const quickAction = useMutation({
    mutationFn: sendQuickAction,
    onSuccess: (res) => {
      toast.push({
        title: res.ok ? "Action started" : "Action returned a warning",
        description: res.message,
        tone: res.ok ? "success" : "error"
      });
      qc.invalidateQueries({ queryKey: ["command-center"] });
    },
    onError: (err: Error) => {
      toast.push({ title: "Action failed", description: err.message, tone: "error" });
    }
  });

  const chatMutation = useMutation({
    mutationFn: sendCommandChat,
    onSuccess: (res) => {
      setMessages((prev) => [...prev, { role: "assistant", text: res.message }]);
      qc.invalidateQueries({ queryKey: ["command-center"] });
    },
    onError: (err: Error) => {
      toast.push({ title: "Chat failed", description: err.message, tone: "error" });
    }
  });

  const preferencesMutation = useMutation({
    mutationFn: patchUiPreferences,
    onSuccess: (data) => {
      applyStatus(data);
      qc.invalidateQueries({ queryKey: ["command-center"] });
    }
  });

  const sendChat = (text = chatInput) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setChatInput("");
    chatMutation.mutate(trimmed);
  };

  const startLiveTrading = () => {
    const confirmed = window.confirm(
      "Live trading will use the live MT5 account and real money. Continue?"
    );
    if (!confirmed) return;
    quickAction.mutate("start_live_trading");
  };

  const toggleSymbol = (symbol: string) => {
    const current = status?.selected_symbols?.length ? status.selected_symbols : [...SYMBOL_OPTIONS];
    const next = new Set(current);
    if (next.has(symbol)) next.delete(symbol);
    else next.add(symbol);
    const selected = Array.from(next);
    if (selected.length === 0) {
      toast.push({ title: "Keep at least one symbol", tone: "error" });
      return;
    }
    preferencesMutation.mutate({ selected_symbols: selected });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-4 py-8 lg:px-8">
      <header className="space-y-4">
        <div className="inline-flex items-center gap-2 rounded-full border border-ember/20 bg-ember/5 px-4 py-2 text-xs uppercase tracking-[0.35em] text-ember">
          <Sparkles className="h-3.5 w-3.5" />
          Autonomous Trading Platform
        </div>
        <div className="grid gap-4 lg:grid-cols-[1.35fr_0.65fr]">
          <div className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-[0_24px_80px_rgba(15,23,42,0.06)]">
            <p className="text-xs uppercase tracking-[0.35em] text-ink/45">Command Center</p>
            <h1 className="mt-3 font-serif text-3xl font-semibold text-ink md:text-4xl">
              Study, improve, backtest, and trade from one place.
            </h1>
            <p className="mt-3 max-w-3xl text-sm text-ink/70">
              The bot works from real documents, real backtests, real trades, and real reports.
              Every action is logged, persisted, and visible here in real time.
            </p>
          </div>
          <div className="rounded-[2rem] border border-ink/10 bg-night p-6 text-mist shadow-[0_24px_80px_rgba(15,23,42,0.1)]">
            <p className="text-xs uppercase tracking-[0.35em] text-mist/50">Current Mode</p>
            <div className="mt-3 flex items-end justify-between gap-4">
              <div>
                <p className="font-serif text-3xl text-mist">{mode}</p>
                <p className="mt-1 text-sm text-mist/70">{currentStep}</p>
              </div>
              <div className="rounded-2xl border border-mist/15 bg-white/5 px-4 py-3 text-right">
                <p className="text-xs uppercase tracking-[0.25em] text-mist/45">Progress</p>
                <p className="mt-1 font-serif text-3xl text-ember">
                  {status?.workflow_progress ?? 0}%
                </p>
              </div>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3 text-xs text-mist/75 md:grid-cols-4">
              <MiniStat label="Docs" value={status?.knowledge_documents ?? 0} />
              <MiniStat label="Strategies" value={status?.strategies_available ?? 0} />
              <MiniStat label="Backtests" value={status?.backtests_completed ?? 0} />
              <MiniStat label="Trades" value={status?.trades_executed ?? 0} />
            </div>
          </div>
        </div>
      </header>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Balance" value={formatMoney(status?.balance_estimate)} tone="teal" />
        <MetricCard label="Equity" value={formatMoney(status?.equity_estimate)} tone="ink" />
        <MetricCard label="Daily PnL" value={formatMoney(dailyPnl)} tone={dailyPnl >= 0 ? "teal" : "ember"} />
        <MetricCard label="Total PnL" value={formatMoney(totalPnl)} tone={totalPnl >= 0 ? "teal" : "ember"} />
        <MetricCard label="Win Rate" value={`${((status?.win_rate ?? 0) * 100).toFixed(1)}%`} tone="ink" />
        <MetricCard label="Last Completed Task" value={status?.last_command ?? "—"} tone="ink" />
        <MetricCard label="Current Step" value={status?.workflow_current_task ?? "—"} tone="ink" />
        <MetricCard label="Kill Switch" value={status?.risk_kill_switch ? "ON" : "OFF"} tone={status?.risk_kill_switch ? "ember" : "teal"} />
      </section>

      <section className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-[0_24px_80px_rgba(15,23,42,0.06)]">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs uppercase tracking-[0.35em] text-ink/45">Main Actions</p>
            <h2 className="mt-2 font-serif text-2xl text-ink">One button for each workflow</h2>
          </div>
          <button
            type="button"
            className="inline-flex items-center gap-2 rounded-full border border-ink/10 bg-white px-4 py-2 text-sm text-ink hover:bg-ink/5"
            onClick={() => quickAction.mutate("refresh_status")}
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        </div>
        <div className="mt-5 grid gap-3 md:grid-cols-2 xl:grid-cols-5">
          <ActionButton
            label="Start Studying"
            icon={<Brain className="h-4 w-4" />}
            busy={quickAction.isPending}
            onClick={() => quickAction.mutate("start_study")}
          />
          <ActionButton
            label="Run Backtest"
            icon={<TrendingUp className="h-4 w-4" />}
            busy={quickAction.isPending}
            onClick={() => quickAction.mutate("run_backtest")}
          />
          <ActionButton
            label="Start Demo Trading"
            icon={<Play className="h-4 w-4" />}
            busy={quickAction.isPending}
            onClick={() => quickAction.mutate("start_demo_trading")}
          />
          <ActionButton
            label="Start Live Trading"
            icon={<ShieldAlert className="h-4 w-4" />}
            busy={quickAction.isPending}
            onClick={startLiveTrading}
          />
          <ActionButton
            label="Stop All"
            icon={<Square className="h-4 w-4" />}
            busy={quickAction.isPending}
            onClick={() => quickAction.mutate("stop_all")}
            danger
          />
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-[0_24px_80px_rgba(15,23,42,0.06)]">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-teal" />
            <div>
              <p className="text-xs uppercase tracking-[0.35em] text-ink/45">Live Activity Timeline</p>
              <h2 className="mt-1 font-serif text-2xl text-ink">Real workflow logs and reports</h2>
            </div>
          </div>
          <div className="mt-5 space-y-3">
            {activityQuery.isLoading && (
              <div className="flex items-center gap-2 text-sm text-ink/55">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading timeline…
              </div>
            )}
            {!activityQuery.isLoading && activity.length === 0 && (
              <p className="text-sm text-ink/55">No workflow activity yet.</p>
            )}
            {activity.map((item: ActivityItem) => (
              <div
                key={item.id}
                className="rounded-2xl border border-ink/10 bg-paper/60 p-4 transition hover:border-teal/30 hover:bg-teal/5"
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.3em] text-ink/45">{item.kind}</p>
                    <p className="mt-1 font-medium text-ink">{item.title}</p>
                    {item.subtitle && <p className="mt-1 text-sm text-ink/60">{item.subtitle}</p>}
                  </div>
                  <p className="shrink-0 text-xs text-ink/45">{new Date(item.created_at).toLocaleString()}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-6">
          <div className="rounded-[2rem] border border-ink/10 bg-white/85 p-6 shadow-[0_24px_80px_rgba(15,23,42,0.06)]">
            <div className="flex items-center gap-2">
              <MessageSquare className="h-5 w-5 text-ember" />
              <div>
                <p className="text-xs uppercase tracking-[0.35em] text-ink/45">AI Chat Box</p>
                <h2 className="mt-1 font-serif text-2xl text-ink">Talk to the bot</h2>
              </div>
            </div>
            <div className="mt-4 space-y-3">
              {messages.map((message, index) => (
                <div
                  key={`${message.role}-${index}`}
                  className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    message.role === "user"
                      ? "ml-8 bg-night text-mist"
                      : "mr-8 border border-ink/10 bg-paper text-ink"
                  }`}
                >
                  {message.text}
                </div>
              ))}
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              {QUICK_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  className="rounded-full border border-ink/10 bg-paper px-3 py-1.5 text-xs text-ink/70 hover:border-teal/30 hover:bg-teal/5"
                  onClick={() => sendChat(prompt)}
                >
                  {prompt}
                </button>
              ))}
            </div>
            <div className="mt-4 flex gap-3">
              <input
                value={chatInput}
                onChange={(event) => setChatInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    event.preventDefault();
                    sendChat();
                  }
                }}
                placeholder="Ask the bot to study, backtest, trade, or explain a decision…"
                className="min-w-0 flex-1 rounded-2xl border border-ink/15 bg-white px-4 py-3 text-sm outline-none ring-teal/30 focus:ring-2"
              />
              <button
                type="button"
                onClick={() => sendChat()}
                disabled={chatMutation.isPending}
                className="inline-flex items-center gap-2 rounded-2xl bg-night px-4 py-3 text-sm text-mist disabled:opacity-50"
              >
                {chatMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                Send
              </button>
            </div>
          </div>

          <div className="rounded-[2rem] border border-ink/10 bg-night p-6 text-mist shadow-[0_24px_80px_rgba(15,23,42,0.1)]">
            <p className="text-xs uppercase tracking-[0.35em] text-mist/45">Trading Symbols</p>
            <div className="mt-4 flex flex-wrap gap-2">
              {SYMBOL_OPTIONS.map((symbol) => {
                const selected = status?.selected_symbols?.includes(symbol) ?? false;
                return (
                  <button
                    key={symbol}
                    type="button"
                    onClick={() => toggleSymbol(symbol)}
                    className={`rounded-full px-3 py-1.5 text-xs font-medium transition ${
                      selected ? "bg-ember text-mist" : "bg-white/10 text-mist/75 hover:bg-white/15"
                    }`}
                  >
                    {symbol}
                  </button>
                );
              })}
            </div>
            <div className="mt-5 grid grid-cols-2 gap-3 text-sm text-mist/75">
              <div className="rounded-2xl border border-white/10 bg-white/5 p-3">
                <p className="text-xs uppercase tracking-[0.25em] text-mist/45">Open positions</p>
                <p className="mt-1 text-2xl font-serif text-mist">{openTrades.length}</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/5 p-3">
                <p className="text-xs uppercase tracking-[0.25em] text-mist/45">Closed trades</p>
                <p className="mt-1 text-2xl font-serif text-mist">{closedTrades.length}</p>
              </div>
            </div>
            {account && (
              <div className="mt-5 rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-mist/80">
                <p className="text-xs uppercase tracking-[0.25em] text-mist/45">Active Account</p>
                <p className="mt-1 font-medium text-mist">{account.environment.toUpperCase()}</p>
                <p className="mt-1 text-mist/70">{account.broker}</p>
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}

function MetricCard({
  label,
  value,
  tone
}: {
  label: string;
  value: string;
  tone: "teal" | "ember" | "ink";
}) {
  const tones: Record<typeof tone, string> = {
    teal: "text-teal",
    ember: "text-ember",
    ink: "text-ink"
  };
  return (
    <div className="rounded-[1.5rem] border border-ink/10 bg-white/85 p-4 shadow-sm">
      <p className="text-[11px] uppercase tracking-[0.3em] text-ink/45">{label}</p>
      <p className={`mt-3 font-serif text-2xl ${tones[tone]}`}>{value}</p>
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 px-3 py-2">
      <p className="text-[10px] uppercase tracking-[0.25em] text-mist/45">{label}</p>
      <p className="mt-1 font-serif text-xl text-mist">{value}</p>
    </div>
  );
}

function ActionButton({
  label,
  icon,
  onClick,
  busy,
  danger
}: {
  label: string;
  icon: React.ReactNode;
  onClick: () => void;
  busy?: boolean;
  danger?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={busy}
      className={`flex items-center justify-center gap-2 rounded-2xl border px-4 py-4 text-sm font-medium transition disabled:opacity-50 ${
        danger
          ? "border-ember/25 bg-ember/5 text-ember hover:bg-ember/10"
          : "border-ink/10 bg-paper text-ink hover:border-teal/30 hover:bg-teal/5"
      }`}
    >
      {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : icon}
      {label}
    </button>
  );
}
