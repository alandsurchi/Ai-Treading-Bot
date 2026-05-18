import { useQuery } from "@tanstack/react-query";

import { getLiveSignals } from "../services/signals";

export function useSignals() {
  return useQuery({
    queryKey: ["signals"],
    queryFn: getLiveSignals
  });
}
