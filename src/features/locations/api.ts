import { useQuery } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { api } from "@/lib/api";
import type { Country } from "@/lib/types";

export const countriesKey = ["countries"];

export const useCountries = () =>
  useQuery({ queryKey: countriesKey, queryFn: () => api<Country[]>(endpoints.countries) });
