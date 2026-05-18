import { apiFetch } from "../lib/api";
import type { Trade, TradeJournalRow } from "../types/api";

export type TradesQuery = {
  accountId?: number;
  limit?: number;
};

export type TradeCreatePayload = {
  account_id: number;
  symbol: string;
  side: string;
  quantity: number;
  entry_price: number;
  opened_at: string;
  status?: string;
};

export function getTrades({ accountId, limit = 200 }: TradesQuery = {}) {
  const params = new URLSearchParams();
  if (accountId) {
    params.set("account_id", accountId.toString());
  }
  params.set("limit", limit.toString());
  const suffix = params.toString();

  return apiFetch<Trade[]>(`/api/trades/?${suffix}`);
}

export type JournalQuery = {
  symbol?: string;
  environment?: "demo" | "live";
  result?: "win" | "loss";
  dateFrom?: string;
  dateTo?: string;
  limit?: number;
};

export function getTradesJournal(query: JournalQuery = {}) {
  const params = new URLSearchParams();
  if (query.symbol) params.set("symbol", query.symbol);
  if (query.environment) params.set("environment", query.environment);
  if (query.result) params.set("result", query.result);
  if (query.dateFrom) params.set("date_from", query.dateFrom);
  if (query.dateTo) params.set("date_to", query.dateTo);
  params.set("limit", String(query.limit ?? 500));
  return apiFetch<TradeJournalRow[]>(`/api/trades/journal?${params.toString()}`);
}

export function createTrade(payload: TradeCreatePayload) {
  return apiFetch<Trade>("/api/trades/", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
