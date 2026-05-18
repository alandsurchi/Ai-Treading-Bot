"use client";

import { useEffect, useState } from "react";

type StreamStatus = "connecting" | "open" | "closed" | "error";

type MarketStreamMessage = {
  type: string;
  timestamp?: string;
  quotes?: Record<string, { bid: number; ask: number }>;
  account?: { balance: number; equity: number; margin: number; margin_free: number };
  positions?: Record<string, unknown>[];
  payload?: Record<string, unknown>;
  status?: string;
  reason?: string;
  symbol?: string;
  trade_id?: number | string;
};

const WS_BASE_URL =
  process.env.NEXT_PUBLIC_WS_BASE_URL ?? "ws://localhost:8000";

export function useMarketStream() {
  const [status, setStatus] = useState<StreamStatus>("connecting");
  const [lastMessage, setLastMessage] = useState<MarketStreamMessage | null>(null);

  useEffect(() => {
    const ws = new WebSocket(`${WS_BASE_URL}/api/ws/market`);

    ws.onopen = () => setStatus("open");
    ws.onclose = () => setStatus("closed");
    ws.onerror = () => setStatus("error");
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as MarketStreamMessage;
        setLastMessage(data);
      } catch {
        setLastMessage({
          type: "raw",
          timestamp: new Date().toISOString(),
          payload: { value: event.data }
        });
      }
    };

    return () => {
      ws.close();
    };
  }, []);

  return { status, lastMessage };
}
