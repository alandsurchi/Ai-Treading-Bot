import { useMutation, useQueryClient } from "@tanstack/react-query";

import { createTrade, type TradeCreatePayload } from "../services/trades";

export function useCreateTrade() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: TradeCreatePayload) => createTrade(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["trades"] });
    }
  });
}
