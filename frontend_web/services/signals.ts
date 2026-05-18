import { apiFetch } from "../lib/api";
import type { Signal } from "../types/api";

export function getLiveSignals() {
  return apiFetch<Signal[]>("/api/signals/live");
}
