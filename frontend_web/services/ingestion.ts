import { apiFetch } from "../lib/api";

export type IngestionRequest = {
  symbol: string;
  timeframe: string;
  start_time: string;
  end_time: string;
};

export type IngestionResponse = {
  symbol: string;
  timeframe: string;
  upserted: number;
};

export function ingestHistorical(payload: IngestionRequest) {
  return apiFetch<IngestionResponse>("/api/ingestion/historical", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
