import { useQuery } from "@tanstack/react-query";

import { getTrades } from "../services/trades";

export function useTrades(accountId?: number) {
  return useQuery({
    queryKey: ["trades", accountId],
    queryFn: () => getTrades({ accountId })
  });
}
