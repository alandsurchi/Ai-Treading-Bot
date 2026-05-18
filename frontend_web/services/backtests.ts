import { apiFetch } from "../lib/api";
import type { BacktestRun } from "../types/api";

export type BacktestRequest = {
  symbol: string;
  timeframe: string;
  strategy?: string;
  limit?: number;
};

export function runBacktest(payload: BacktestRequest) {
  return apiFetch<BacktestRun>("/api/backtests/run", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function listBacktests(limit = 50) {
  return apiFetch<BacktestRun[]>(`/api/backtests/runs?limit=${limit}`);
}
