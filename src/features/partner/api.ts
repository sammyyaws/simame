import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { api } from "@/lib/api";
import type { Branch, Partner, Price, PriceList, Schedule } from "@/lib/types";

type Profile = { partner: Partner | null };

export type PartnerDetails = Pick<Partner, "name" | "phone" | "email" | "country">;
export type BranchDetails = Pick<
  Branch,
  | "name"
  | "phone"
  | "city"
  | "address"
  | "landmark"
  | "latitude"
  | "longitude"
  | "is_active"
  | "turnaround_hours"
  | "express_hours"
  | "offers_self_service"
  | "offers_partner_rider"
  | "offers_simame_rider"
  | "partner_delivery_fee"
>;

const keys = {
  profile: ["partner", "profile"],
  branches: ["partner", "branches"],
  branch: (id: string) => ["partner", "branches", id],
  prices: (id: string) => ["partner", "branches", id, "prices"],
};

export const usePartner = () =>
  useQuery({ queryKey: keys.profile, queryFn: () => api<Profile>(endpoints.partnerProfile) });

/** Changes that return the whole profile put it straight into the cache. */
function useProfileMutation<V>(send: (values: V) => Promise<Profile>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: (profile) => client.setQueryData(keys.profile, profile),
  });
}

export const useRegisterPartner = () =>
  useProfileMutation((body: PartnerDetails) =>
    api<Profile>(endpoints.partnerProfile, { method: "POST", body }),
  );

export const useUpdatePartner = () =>
  useProfileMutation((body: Partial<Partner>) =>
    api<Profile>(endpoints.partnerProfile, { method: "PATCH", body }),
  );

export const useSavePaymentAccount = () =>
  useProfileMutation((body: { network: string; number: string; name: string }) =>
    api<Profile>(endpoints.partnerPaymentAccount, { method: "POST", body }),
  );

/** Banks and mobile money networks the payment company can send money to. */
export const useNetworks = () =>
  useQuery({
    queryKey: ["partner", "networks"],
    queryFn: () => api<{ code: string; name: string }[]>(endpoints.partnerPaymentAccount),
  });

export const useSubmitPartner = () =>
  useProfileMutation(() => api<Profile>(endpoints.partnerSubmit, { method: "POST" }));

export const useUploadDocument = () =>
  useProfileMutation(({ type, file }: { type: string; file: File }) => {
    const body = new FormData();
    body.set("type", type);
    body.set("file", file);
    return api<Profile>(endpoints.partnerDocuments, { method: "POST", body });
  });

export const useBranches = () =>
  useQuery({ queryKey: keys.branches, queryFn: () => api<Branch[]>(endpoints.partnerBranches) });

export const useBranch = (id: string) =>
  useQuery({
    queryKey: keys.branch(id),
    queryFn: () => api<Branch>(endpoints.partnerBranch(id)),
  });

/** A branch change can also finish an application step, so the lists are loaded again. */
function useBranchMutation<V>(send: (values: V) => Promise<Branch>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: (branch) => {
      client.setQueryData(keys.branch(branch.id), branch);
      return Promise.all([
        client.invalidateQueries({ queryKey: keys.branches, exact: true }),
        client.invalidateQueries({ queryKey: keys.profile }),
      ]);
    },
  });
}

export const useCreateBranch = () =>
  useBranchMutation((body: BranchDetails) =>
    api<Branch>(endpoints.partnerBranches, { method: "POST", body }),
  );

export const useUpdateBranch = (id: string) =>
  useBranchMutation((body: BranchDetails) =>
    api<Branch>(endpoints.partnerBranch(id), { method: "PATCH", body }),
  );

export const useBranchPhoto = (id: string) =>
  useBranchMutation((file: File) => {
    const body = new FormData();
    body.set("file", file);
    return api<Branch>(endpoints.partnerBranchPhoto(id), { method: "POST", body });
  });

export const useSetSchedule = (id: string) =>
  useBranchMutation((body: Schedule) =>
    api<Branch>(endpoints.partnerSchedule(id), { method: "PUT", body }),
  );

export const usePrices = (id: string) =>
  useQuery({
    queryKey: keys.prices(id),
    queryFn: () => api<PriceList>(endpoints.partnerPrices(id)),
  });

export function useSetPrices(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (prices: Omit<Price, "currency">[]) =>
      api<PriceList>(endpoints.partnerPrices(id), { method: "PUT", body: { prices } }),
    onSuccess: (list) => {
      client.setQueryData(keys.prices(id), list);
      return Promise.all([
        client.invalidateQueries({ queryKey: keys.branches, exact: true }),
        client.invalidateQueries({ queryKey: keys.branch(id), exact: true }),
        client.invalidateQueries({ queryKey: keys.profile }),
      ]);
    },
  });
}
