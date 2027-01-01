import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { orderKey } from "@/features/orders/api";
import { api } from "@/lib/api";
import type {
  Address,
  CustomerOrder,
  Laundry,
  LaundrySummary,
  Quote,
  QuoteRequest,
} from "@/lib/types";

const addressesKey = ["addresses"];

export const useLaundries = (filters: Record<string, string>) => {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  return useQuery({
    queryKey: ["laundries", query.toString()],
    queryFn: () => api<LaundrySummary[]>(`${endpoints.branches}?${query}`),
  });
};

export const useLaundry = (id: string) =>
  useQuery({ queryKey: ["laundry", id], queryFn: () => api<Laundry>(endpoints.branch(id)) });

export const useAddresses = (isSignedIn: boolean) =>
  useQuery({
    queryKey: addressesKey,
    queryFn: () => api<Address[]>(endpoints.addresses),
    enabled: isSignedIn,
  });

export function useSaveAddress() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: Omit<Address, "id">) =>
      api<Address>(endpoints.addresses, { method: "POST", body }),
    onSuccess: () => client.invalidateQueries({ queryKey: addressesKey }),
  });
}

export const useQuote = () =>
  useMutation({
    mutationFn: (body: QuoteRequest) => api<Quote>(endpoints.quotes, { method: "POST", body }),
  });

/** Place a new order, or move one whose laundry could not take it. */
export function usePlaceOrder(moving: string | null) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (quote: string) =>
      api<CustomerOrder>(moving ? `${endpoints.orders}${moving}/move/` : endpoints.orders, {
        method: "POST",
        body: { quote },
      }),
    onSuccess: (order) => client.setQueryData(orderKey("customer", order.id), order),
  });
}
