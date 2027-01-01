/** Shapes returned by the API. Money is in the currency's smallest unit. */

export type Role = "customer" | "partner" | "rider" | "administrator" | "super_administrator";

export type User = {
  id: string;
  phone: string;
  full_name: string;
  email: string;
  roles: Role[];
};

export type City = {
  id: string;
  slug: string;
  name: string;
  country: string;
  currency: string;
  timezone: string;
  latitude: string;
  longitude: string;
  radius_km: string;
  accepts_partners: boolean;
  accepts_orders: boolean;
};

export type Country = { id: string; code: string; name: string; currency: string; cities: City[] };

export type Region = { id: string; country: string; name: string };
export type AdminCountry = Omit<Country, "cities"> & { regions: Region[] };

export type CityPricing = {
  road_factor: string;
  max_distance_km: string;
  minimum_order: number;
  express_charge: number;
  rider_commission_rate: string;
  distance_bands: { up_to_km: string; fee: number }[];
};

export type AdminCity = City & { region: string; pricing: CityPricing };

export type CatalogueItem = {
  id: string;
  slug: string;
  name: string;
  description?: string;
  position: number;
  is_active: boolean;
};

export type Catalogue = { services: CatalogueItem[]; garment_types: CatalogueItem[] };

export type Price = { service: string; garment_type: string; amount: number; currency: string };
export type PriceList = { currency: string; prices: Price[] };

export type PartnerStatus = "draft" | "submitted" | "approved" | "rejected" | "suspended";
export type PartnerStep = "documents" | "branches" | "schedule" | "prices";

export type PartnerDocument = {
  type: string;
  name: string;
  is_required: boolean;
  uploaded_at: string | null;
  url: string | null;
};

export type Partner = {
  id: string;
  name: string;
  phone: string;
  email: string;
  country: string;
  status: PartnerStatus;
  status_reason: string;
  is_editable: boolean;
  submitted_at: string | null;
  decided_at: string | null;
  documents: PartnerDocument[];
  document_rules: { max_bytes: number; extensions: string[] };
  missing_steps: PartnerStep[];
};

export type Schedule = {
  daily_capacity: number | null;
  hours: { weekday: number; opens_at: string; closes_at: string }[];
  special_days: { date: string; max_orders: number }[];
};

export type Branch = {
  id: string;
  name: string;
  phone: string;
  city: string;
  city_name: string;
  currency: string;
  address: string;
  landmark: string;
  latitude: string;
  longitude: string;
  is_active: boolean;
  schedule: Schedule;
  price_count: number;
};

export type PartnerDecision = "approve" | "reject" | "suspend" | "reinstate";

export type PartnerSummary = Pick<Partner, "id" | "name" | "phone" | "status" | "submitted_at"> & {
  owner_phone: string;
  country_name: string;
};

export type AdminPartner = Partner & {
  owner_name: string;
  owner_phone: string;
  branches: (Branch & { prices: Price[] })[];
  available_decisions: { decision: PartnerDecision; needs_reason: boolean }[];
};

export type Page<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};
