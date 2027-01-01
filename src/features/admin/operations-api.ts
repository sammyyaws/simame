import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { api } from "@/lib/api";
import type {
  AdminClaim,
  CommissionRule,
  DispatchLine,
  FinanceReport,
  Page,
  Payout,
  Refund,
  Rider,
  RiderFile,
  RiderStatus,
  User,
  Workload,
} from "@/lib/types";

const keys = {
  operations: ["operations"],
  list: (endpoint: string, query: string) => ["operations", endpoint, query],
};

/** A list or a single record. Everything here is reloaded after any change below. */
const useAdminData = <T>(endpoint: string, filters: Record<string, string> = {}) => {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  return useQuery({
    queryKey: keys.list(endpoint, query.toString()),
    queryFn: () => api<T>(`${endpoint}${query.size ? `?${query}` : ""}`),
    placeholderData: keepPreviousData,
  });
};

type Method = "POST" | "PATCH" | "DELETE";

/** Send one change. These screens feed each other, so they all reload afterwards. */
export function useAdminChange<R = unknown>() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({
      path,
      body,
      method = "POST",
    }: {
      path: string;
      body?: object;
      method?: Method;
    }) => api<R>(path, { method, body }),
    onSuccess: () =>
      Promise.all([
        client.invalidateQueries({ queryKey: keys.operations }),
        client.invalidateQueries({ queryKey: ["orders"] }),
      ]),
  });
}

export const useWorkload = () => useAdminData<Workload>(endpoints.adminWorkload);

export const useDispatch = (page: number) =>
  useAdminData<Page<DispatchLine>>(endpoints.adminDispatch, { page: String(page) });

export const useRiders = (filters: { status?: RiderStatus; page?: string; page_size?: string }) =>
  useAdminData<Page<Rider>>(endpoints.adminRiders, filters);
export const useRider = (id: string) => useAdminData<Rider>(`${endpoints.adminRiders}${id}/`);

export function riderFileBody(kind: RiderFile, file: File) {
  const body = new FormData();
  body.set("kind", kind);
  body.set("file", file);
  return body;
}

export const useAdminClaims = (statuses: string[], page: number) =>
  useAdminData<Page<AdminClaim>>(endpoints.adminClaims, {
    status__in: statuses.join(","),
    page: String(page),
  });
export const useAdminClaim = (id: string) =>
  useAdminData<AdminClaim>(`${endpoints.adminClaims}${id}/`);

export const useFinance = (period: { start: string; end: string }) =>
  useAdminData<FinanceReport[]>(endpoints.adminFinance, period);
export const usePayouts = (page: number) =>
  useAdminData<Page<Payout>>(endpoints.adminPayouts, { status: "pending", page: String(page) });
export const useFailedRefunds = (page: number) =>
  useAdminData<Page<Refund>>(endpoints.adminRefunds, {
    status__in: "failed,pending",
    page: String(page),
  });

export const useSettings = () => useAdminData<Record<string, number>>(endpoints.adminSettings);
export const useCommissionRules = () => useAdminData<CommissionRule[]>(endpoints.adminCommission);
export const useTeam = () => useAdminData<User[]>(endpoints.adminTeam);
