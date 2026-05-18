import { apiFetch } from "../lib/api";
import type { Settings } from "../types/api";

export function getSettings() {
  return apiFetch<Settings>("/api/settings/");
}

export function updateKillSwitch(enabled: boolean) {
  return apiFetch<Settings>("/api/settings/kill-switch", {
    method: "POST",
    body: JSON.stringify({ enabled })
  });
}

export function patchPlatformPreferences(payload: Record<string, unknown>) {
  return apiFetch<Settings>("/api/settings/preferences", {
    method: "PATCH",
    body: JSON.stringify(payload)
  });
}

export function testMt5Connection(payload: {
  mt5_login?: number | null;
  mt5_password?: string | null;
  mt5_server?: string | null;
  mt5_path?: string | null;
}) {
  return apiFetch<{ success: boolean; message: string }>("/api/settings/test-mt5", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}
