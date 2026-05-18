import { useMutation, useQueryClient } from "@tanstack/react-query";

import {
  submitExecutionOrder,
  type ExecutionOrderRequest
} from "../services/execution";

export function useExecuteOrder() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: ExecutionOrderRequest) => submitExecutionOrder(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["trades"] });
    }
  });
}
