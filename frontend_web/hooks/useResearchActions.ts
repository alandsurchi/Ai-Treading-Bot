import { useQuery } from "@tanstack/react-query";

import { listResearchActions } from "../services/research";

export function useResearchActions(limit = 50) {
  return useQuery({
    queryKey: ["research-actions", limit],
    queryFn: () => listResearchActions(limit)
  });
}
