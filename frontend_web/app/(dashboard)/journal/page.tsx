"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { getTradesJournal, type JournalQuery } from "../../../services/trades";

function num(v: string | number | null | undefined) {
  if (v === null || v === undefined) return null;
  const n = typeof v === "number" ? v : parseFloat(String(v));
  return Number.isFinite(n) ? n : null;
}

export default function JournalPage() {
  const [symbol, setSymbol] = useState("");
  const [environment, setEnvironment] = useState<"" | "demo" | "live">("");
  const [result, setResult] = useState<"" | "win" | "loss">("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const queryParams = useMemo((): JournalQuery => {
    const q: JournalQuery = { limit: 500 };
    if (symbol.trim()) q.symbol = symbol.trim().toUpperCase();
    if (environment) q.environment = environment;
    if (result) q.result = result;
    if (dateFrom) q.dateFrom = new Date(dateFrom).toISOString();
    if (dateTo) q.dateTo = new Date(dateTo).toISOString();
    return q;
  }, [symbol, environment, result, dateFrom, dateTo]);

  const tradesQuery = useQuery({
    queryKey: ["trades-journal", queryParams],
    queryFn: () => getTradesJournal(queryParams)
  });

  const rows = tradesQuery.data ?? [];

  return (
    <section className="mx-auto max-w-[110rem] space-y-6 px-4 py-8 lg:px-8">
      <header>
        <p className="text-xs uppercase tracking-[0.35em] text-ink/50">Journal</p>
        <h1 className="font-serif text-3xl font-semibold text-ink">Completed trades</h1>
        <p className="mt-2 max-w-2xl text-sm text-ink/70">
          Demo and live fills with strategy context. Filters apply server-side.
        </p>
      </header>

      <div className="flex flex-wrap gap-3 rounded-2xl border border-ink/10 bg-white/80 p-4">
        <input
          placeholder="Symbol"
          className="rounded-xl border border-ink/15 px-3 py-2 text-sm"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
        />
        <select
          className="rounded-xl border border-ink/15 px-3 py-2 text-sm"
          value={environment}
          onChange={(e) => {
            const v = e.target.value;
            setEnvironment(v === "demo" || v === "live" ? v : "");
          }}
        >
          <option value="">All accounts</option>
          <option value="demo">Demo</option>
          <option value="live">Live</option>
        </select>
        <select
          className="rounded-xl border border-ink/15 px-3 py-2 text-sm"
          value={result}
          onChange={(e) => {
            const v = e.target.value;
            setResult(v === "win" || v === "loss" ? v : "");
          }}
        >
          <option value="">All outcomes</option>
          <option value="win">Win</option>
          <option value="loss">Loss</option>
        </select>
        <input
          type="date"
          className="rounded-xl border border-ink/15 px-3 py-2 text-sm"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
        />
        <input
          type="date"
          className="rounded-xl border border-ink/15 px-3 py-2 text-sm"
          value={dateTo}
          onChange={(e) => setDateTo(e.target.value)}
        />
      </div>

      <div className="overflow-x-auto rounded-3xl border border-ink/10 bg-white/90 shadow-sm">
        <table className="min-w-full border-collapse text-left text-sm">
          <thead className="bg-night/5 text-xs uppercase tracking-widest text-ink/55">
            <tr>
              <th className="px-3 py-3">Symbol</th>
              <th className="px-3 py-3">Dir</th>
              <th className="px-3 py-3">Entry</th>
              <th className="px-3 py-3">SL</th>
              <th className="px-3 py-3">TP</th>
              <th className="px-3 py-3">Qty</th>
              <th className="px-3 py-3">Open</th>
              <th className="px-3 py-3">Close</th>
              <th className="px-3 py-3">P/L</th>
              <th className="px-3 py-3">Result</th>
              <th className="px-3 py-3">Acct</th>
              <th className="px-3 py-3">Strategy</th>
              <th className="px-3 py-3">Conf</th>
              <th className="px-3 py-3">Reasoning</th>
            </tr>
          </thead>
          <tbody>
            {tradesQuery.isLoading && (
              <tr>
                <td colSpan={14} className="px-4 py-8 text-center text-ink/50">
                  Loading…
                </td>
              </tr>
            )}
            {!tradesQuery.isLoading &&
              rows.map((t) => {
                const pnl = num(t.pnl);
                const res =
                  t.closed_at == null
                    ? "Open"
                    : pnl == null
                      ? "—"
                      : pnl > 0
                        ? "Win"
                        : pnl < 0
                          ? "Loss"
                          : "Flat";
                return (
                  <tr key={t.id} className="border-t border-ink/10 hover:bg-paper/80">
                    <td className="px-3 py-2 font-medium">{t.symbol}</td>
                    <td className="px-3 py-2 uppercase">{t.side}</td>
                    <td className="px-3 py-2">{num(t.entry_price)?.toFixed(5) ?? "—"}</td>
                    <td className="px-3 py-2">{num(t.stop_loss)?.toFixed(5) ?? "—"}</td>
                    <td className="px-3 py-2">{num(t.take_profit)?.toFixed(5) ?? "—"}</td>
                    <td className="px-3 py-2">{num(t.quantity)?.toFixed(4) ?? "—"}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-xs text-ink/70">
                      {t.opened_at}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-xs text-ink/70">
                      {t.closed_at ?? "—"}
                    </td>
                    <td className="px-3 py-2">{pnl != null ? pnl.toFixed(2) : "—"}</td>
                    <td className="px-3 py-2">{res}</td>
                    <td className="px-3 py-2 text-xs uppercase">
                      {t.account_environment ?? "—"}
                    </td>
                    <td className="px-3 py-2 text-xs">{t.strategy_name ?? "—"}</td>
                    <td className="px-3 py-2">{t.confidence ?? "—"}</td>
                    <td className="max-w-xs px-3 py-2 text-xs text-ink/70">
                      {t.reasoning ?? "—"}
                    </td>
                  </tr>
                );
              })}
            {!tradesQuery.isLoading && rows.length === 0 && (
              <tr>
                <td colSpan={14} className="px-4 py-10 text-center text-ink/55">
                  No trades match these filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
