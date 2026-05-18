import { useQuery } from "@tanstack/react-query";

import { getRiskLimits } from "../services/risk";

export function useRiskLimits() {
  return useQuery({
    queryKey: ["risk-limits"],
    queryFn: getRiskLimits
  });
}
