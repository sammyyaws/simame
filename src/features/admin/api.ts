import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { catalogueKey } from "@/features/catalogue/api";
import { countriesKey } from "@/features/locations/api";
import { api } from "@/lib/api";
import type {
  AdminCity,
  AdminCountry,
  AdminPartner,
  CatalogueItem,
  CityPricing,
  Page,
  PartnerDecision,
  PartnerStatus,
  PartnerSummary,
  Region,
} from "@/lib/types";

const keys = {
  partners: ["admin", "partners"],
  partner: (id: string) => ["admin", "partners", id],
  cities: ["admin", "cities"],
  countries: ["admin", "countries"],
  catalogue: (endpoint: string) => ["admin", "catalogue", endpoint],
};

/** Save something, then reload every list that could show it. */
function useAdminMutation<V, R>(send: (values: V) => Promise<R>, ...stale: string[][]) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: () => Promise.all(stale.map((queryKey) => client.invalidateQueries({ queryKey }))),
  });
}

export const useAdminPartners = (status: PartnerStatus, page: number) =>
  useQuery({
    queryKey: [...keys.partners, { status, page }],
    queryFn: () =>
      api<Page<PartnerSummary>>(
        `${endpoints.adminPartners}?${new URLSearchParams({ status, page: String(page) })}`,
      ),
    placeholderData: keepPreviousData,
  });

export const useAdminPartner = (id: string) =>
  useQuery({
    queryKey: keys.partner(id),
    queryFn: () => api<AdminPartner>(endpoints.adminPartner(id)),
  });

export const useDecide = (id: string) =>
  useAdminMutation(
    (body: { decision: PartnerDecision; reason: string }) =>
      api<AdminPartner>(endpoints.adminDecision(id), { method: "POST", body }),
    keys.partners,
  );

export const useAdminCities = (page: number) =>
  useQuery({
    queryKey: [...keys.cities, { page }],
    queryFn: () =>
      api<Page<AdminCity>>(
        `${endpoints.adminCities}?${new URLSearchParams({ page: String(page) })}`,
      ),
    placeholderData: keepPreviousData,
  });

export const useAdminCity = (id: string) =>
  useQuery({
    queryKey: [...keys.cities, id],
    queryFn: () => api<AdminCity>(endpoints.adminCity(id)),
  });

export const useAdminCountries = () =>
  useQuery({
    queryKey: keys.countries,
    queryFn: () => api<AdminCountry[]>(endpoints.adminCountries),
  });

export const useAddRegion = () =>
  useAdminMutation(
    (body: Omit<Region, "id">) => api<Region>(endpoints.adminRegions, { method: "POST", body }),
    keys.countries,
  );

type CityInput = Omit<AdminCity, "id" | "country" | "currency" | "pricing">;

export const useAddCity = () =>
  useAdminMutation(
    (body: CityInput & { pricing: CityPricing }) =>
      api<AdminCity>(endpoints.adminCities, { method: "POST", body }),
    keys.cities,
    countriesKey,
  );

export const useUpdateCity = (id: string) =>
  useAdminMutation(
    (body: CityInput) => api<AdminCity>(endpoints.adminCity(id), { method: "PATCH", body }),
    keys.cities,
    countriesKey,
  );

export const useUpdatePricing = (id: string) =>
  useAdminMutation(
    (body: CityPricing) => api<CityPricing>(endpoints.adminPricing(id), { method: "PATCH", body }),
    keys.cities,
  );

export const useAdminCatalogue = (endpoint: string) =>
  useQuery({
    queryKey: keys.catalogue(endpoint),
    queryFn: () => api<CatalogueItem[]>(endpoint),
  });

export const useAddCatalogueItem = (endpoint: string) =>
  useAdminMutation(
    (body: Partial<CatalogueItem>) => api<CatalogueItem>(endpoint, { method: "POST", body }),
    keys.catalogue(endpoint),
    catalogueKey,
  );

export const useSwitchCatalogueItem = (endpoint: string) =>
  useAdminMutation(
    ({ id, is_active }: Pick<CatalogueItem, "id" | "is_active">) =>
      api<CatalogueItem>(`${endpoint}${id}/`, { method: "PATCH", body: { is_active } }),
    keys.catalogue(endpoint),
    catalogueKey,
  );
