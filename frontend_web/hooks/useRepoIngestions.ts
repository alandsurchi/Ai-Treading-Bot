import { useQuery } from "@tanstack/react-query";

import { listRepoIngestions } from "../services/research";

export function useRepoIngestions(limit = 50) {
  return useQuery({
    queryKey: ["repo-ingestions", limit],
    queryFn: () => listRepoIngestions(limit)
  });
}
