import { useQuery } from "@tanstack/react-query";

import { listAuditLogs } from "../services/auditLogs";

export function useAuditLogs(limit = 100) {
  return useQuery({
    queryKey: ["audit-logs", limit],
    queryFn: () => listAuditLogs(limit)
  });
}
