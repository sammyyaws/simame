import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { api } from "@/lib/api";
import type {
  AdminOrder,
  CustomerOrder,
  OrderPhoto,
  OrderSummary,
  Page,
  PartnerOrder,
  Payment,
  PhotoStage,
} from "@/lib/types";

/** Customers, laundries and administrators each have their own view of the same orders. */
type Views = { customer: CustomerOrder; partner: PartnerOrder; admin: AdminOrder };
type Viewer = keyof Views;

const roots: Record<Viewer, string> = {
  customer: endpoints.orders,
  partner: endpoints.partnerOrders,
  admin: endpoints.adminOrders,
};
const REFRESH_MS = 30_000;
export const orderKey = (viewer: Viewer, id?: string) => ["orders", viewer, ...(id ? [id] : [])];

export function useOrders(viewer: Viewer, filters: Record<string, string>) {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  return useQuery({
    queryKey: [...orderKey(viewer), "list", query.toString()],
    queryFn: () => api<Page<OrderSummary>>(`${roots[viewer]}?${query}`),
    placeholderData: keepPreviousData,
    refetchInterval: REFRESH_MS,
  });
}

export const useOrder = <V extends Viewer>(viewer: V, id: string) =>
  useQuery({
    queryKey: orderKey(viewer, id),
    queryFn: () => api<Views[V]>(`${roots[viewer]}${id}/`),
    staleTime: 0, // Others change orders too, so always check when a page opens.
    refetchInterval: REFRESH_MS,
  });

/** Every action answers with the order as it is now, which replaces the one on screen. */
export function useOrderAction<V extends Viewer>(viewer: V, id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ action, body = {} }: { action: string; body?: object }) =>
      api<Views[V] | undefined>(`${roots[viewer]}${id}/${action}/`, { method: "POST", body }),
    onSuccess: (order) => {
      if (order) client.setQueryData(orderKey(viewer, id), order);
      return client.invalidateQueries({ queryKey: [...orderKey(viewer), "list"] });
    },
  });
}

export function useAddPhoto(viewer: "customer" | "partner", id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ file, stage }: { file: File; stage?: PhotoStage }) => {
      const body = new FormData();
      body.set("file", file);
      if (stage) body.set("stage", stage);
      return api<OrderPhoto>(`${roots[viewer]}${id}/photos/`, { method: "POST", body });
    },
    onSuccess: () => client.invalidateQueries({ queryKey: orderKey(viewer, id) }),
  });
}

/** Opens the payment company's page. */
export const usePay = () =>
  useMutation({
    mutationFn: async (order: string) => {
      const payment = await api<Payment>(`${endpoints.orders}${order}/pay/`, { method: "POST" });
      window.location.assign(payment.checkout_url);
    },
  });

export const useCollectionCode = (order: string) =>
  useMutation({
    mutationFn: () =>
      api<{ code: string }>(`${endpoints.orders}${order}/collection-code/`, { method: "POST" }),
  });
