import { useQuery } from "@tanstack/react-query";

import { listResearchReports } from "../services/research";

export function useResearchReports(limit = 50) {
  return useQuery({
    queryKey: ["research-reports", limit],
    queryFn: () => listResearchReports(limit)
  });
}
