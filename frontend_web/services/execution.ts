import { apiFetch } from "../lib/api";

export type ExecutionOrderRequest = {
  account_id: number;
  symbol: string;
  side: string;
  quantity: number;
  entry_price: number;
  spread?: number;
  slippage?: number;
  mode?: string;
  stop_loss?: number;
  take_profit?: number;
};

export type ExecutionOrderResponse = {
  accepted: boolean;
  status: string;
  reason?: string | null;
  trade_id?: number | null;
  notional?: number | null;
};

export function submitExecutionOrder(payload: ExecutionOrderRequest) {
  return apiFetch<ExecutionOrderResponse>("/api/execution/orders", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
