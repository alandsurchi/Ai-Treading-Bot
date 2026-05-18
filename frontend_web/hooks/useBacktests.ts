import { useQuery } from "@tanstack/react-query";

import { listBacktests } from "../services/backtests";

export function useBacktests(limit = 50) {
  return useQuery({
    queryKey: ["backtests", limit],
    queryFn: () => listBacktests(limit)
  });
}
