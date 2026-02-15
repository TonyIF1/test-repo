import { useQuery } from "@tanstack/react-query";
import api from "../services/api";
import type { CashFlowForecast } from "../types";

export function useCashFlowForecast(monthsAhead = 6) {
  return useQuery<CashFlowForecast>({
    queryKey: ["forecast", monthsAhead],
    queryFn: () =>
      api
        .get("/reports/cash-flow-forecast", {
          params: { months_ahead: monthsAhead },
        })
        .then((r) => r.data),
  });
}
