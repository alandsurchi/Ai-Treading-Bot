import { apiFetch } from "../lib/api";
import type { AuditLog } from "../types/api";

export function listAuditLogs(limit = 100) {
  return apiFetch<AuditLog[]>(`/api/audit-logs/?limit=${limit}`);
}
