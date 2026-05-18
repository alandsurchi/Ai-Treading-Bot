import { apiFetch } from "../lib/api";

export type RiskLimits = {
  risk_max_notional: number;
  risk_min_quantity: number;
  risk_max_spread: number;
  risk_max_slippage: number;
  execution_mode: string;
  kill_switch_enabled: boolean;
};

export function getRiskLimits() {
  return apiFetch<RiskLimits>("/api/risk/limits");
}
