import { array, object } from "yup";

import { text } from "@/content";
import { fromInput, toInput } from "@/lib/money";
import type { AdminCity, CityPricing } from "@/lib/types";
import {
  latitude,
  longitude,
  money,
  percentage,
  positiveNumber,
  requiredText,
  slug,
} from "@/lib/validation";

/** Turns city data into form text and back, so the forms only deal with what people type. */
export type PricingValues = {
  road_factor: string;
  minimum_order: string;
  express_charge: string;
  compensation_cap: string;
  rider_commission_rate: string;
  distance_bands: { up_to_km: string; fee: string }[];
};

export const pricingSchema = (currency: string) =>
  object({
    road_factor: positiveNumber(2),
    minimum_order: money(currency),
    express_charge: money(currency),
    compensation_cap: money(currency),
    rider_commission_rate: percentage,
    distance_bands: array()
      .of(object({ up_to_km: positiveNumber(2), fee: money(currency) }))
      .min(1, text.validation.required),
  });

export const toPricingValues = (pricing: CityPricing, currency: string): PricingValues => ({
  road_factor: pricing.road_factor,
  rider_commission_rate: pricing.rider_commission_rate,
  minimum_order: toInput(pricing.minimum_order, currency),
  express_charge: toInput(pricing.express_charge, currency),
  compensation_cap: toInput(pricing.compensation_cap, currency),
  distance_bands: pricing.distance_bands.map((band) => ({
    up_to_km: band.up_to_km,
    fee: toInput(band.fee, currency),
  })),
});

export function toPricing(values: PricingValues, currency: string): CityPricing {
  const amount = (typed: string) => fromInput(typed, currency) ?? 0;
  const bands = values.distance_bands
    .map((band) => ({ up_to_km: band.up_to_km, fee: amount(band.fee) }))
    .sort((a, b) => Number(a.up_to_km) - Number(b.up_to_km));
  return {
    road_factor: values.road_factor,
    rider_commission_rate: values.rider_commission_rate,
    minimum_order: amount(values.minimum_order),
    express_charge: amount(values.express_charge),
    compensation_cap: amount(values.compensation_cap),
    distance_bands: bands,
    // The furthest distance with a fee is the city's limit.
    max_distance_km: bands.at(-1)?.up_to_km ?? "",
  };
}

export const emptyPricing: PricingValues = {
  road_factor: "",
  minimum_order: "",
  express_charge: "",
  compensation_cap: "",
  rider_commission_rate: "",
  distance_bands: [{ up_to_km: "", fee: "" }],
};

export type CityValues = Pick<
  AdminCity,
  | "name"
  | "slug"
  | "region"
  | "timezone"
  | "latitude"
  | "longitude"
  | "radius_km"
  | "accepts_partners"
  | "accepts_orders"
>;

export const cityShape = {
  name: requiredText,
  slug,
  region: requiredText,
  timezone: requiredText,
  latitude,
  longitude,
  radius_km: positiveNumber(1),
};

export const toCityValues = (city?: AdminCity): CityValues => ({
  name: city?.name ?? "",
  slug: city?.slug ?? "",
  region: city?.region ?? "",
  timezone: city?.timezone ?? "",
  latitude: city?.latitude ?? "",
  longitude: city?.longitude ?? "",
  radius_km: city?.radius_km ?? "",
  accepts_partners: city?.accepts_partners ?? true,
  accepts_orders: city?.accepts_orders ?? false,
});
