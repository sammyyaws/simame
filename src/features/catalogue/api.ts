import { useQuery } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { api } from "@/lib/api";
import type { Catalogue } from "@/lib/types";

export const catalogueKey = ["catalogue"];

export const useCatalogue = () =>
  useQuery({ queryKey: catalogueKey, queryFn: () => api<Catalogue>(endpoints.catalogue) });
