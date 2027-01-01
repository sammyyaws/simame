import { lazy, object, string } from "yup";

import { text } from "@/content";
import type { CustomerOrder, HandoverMethod, Laundry, QuoteRequest, RiderPlace } from "@/lib/types";
import { latitude, longitude, phone, requiredText } from "@/lib/validation";

/** The booking form's values, and how they turn into a request for a price. */
export type BookingValues = {
  /** Quantities by service and then garment. */
  basket: Record<string, Record<string, number>>;
  inbound: HandoverMethod;
  return_trip: HandoverMethod;
  place: RiderPlace;
  is_same_place: boolean;
  return_place: RiderPlace;
  label: string;
  scheduled_date: string;
  is_express: boolean;
};

export const MAX_OF_ONE_ITEM = 200;

const emptyPlace = (phoneNumber: string): RiderPlace => ({
  phone: phoneNumber,
  address: "",
  landmark: "",
  latitude: "",
  longitude: "",
});

export const needsRider = (method: HandoverMethod) => method !== "self_service";

/** Which addresses the form has to ask for. */
export function neededPlaces(values: BookingValues) {
  const goes = needsRider(values.inbound);
  const comes = needsRider(values.return_trip);
  return { first: goes || comes, second: goes && comes && !values.is_same_place };
}

const place = object({ phone, address: requiredText, landmark: requiredText, latitude, longitude });

export const bookingSchema = lazy((values: BookingValues) => {
  const { first, second } = neededPlaces(values);
  return object({
    scheduled_date: requiredText,
    basket: object().test("any", text.booking.emptyBasket, () => basketCount(values) > 0),
    ...(first && { place }),
    ...(second && { return_place: place }),
    label: string().max(60),
  });
});

export const basketCount = ({ basket }: Pick<BookingValues, "basket">) =>
  Object.values(basket)
    .flatMap((garments) => Object.values(garments))
    .reduce((sum, quantity) => sum + quantity, 0);

export const basketTotal = ({ basket }: Pick<BookingValues, "basket">, laundry: Laundry) =>
  laundry.prices.reduce(
    (sum, price) => sum + price.amount * (basket[price.service]?.[price.garment_type] ?? 0),
    0,
  );

/** Start from an earlier order when there is one, keeping only what this laundry offers. */
export function startValues(
  laundry: Laundry,
  userPhone: string,
  earlier?: CustomerOrder,
): BookingValues {
  const basket: BookingValues["basket"] = {};
  for (const { service, garment_type } of laundry.prices) {
    const line = earlier?.items.find(
      (item) => item.service === service && item.garment_type === garment_type,
    );
    (basket[service] ??= {})[garment_type] = line?.quantity ?? 0;
  }
  const offered = laundry.delivery.map(({ method }) => method);
  const methodOf = (direction: "inbound" | "return") => {
    const before = earlier?.handovers.find((h) => h.direction === direction)?.method;
    return before && offered.includes(before) ? before : offered[0];
  };
  const earlierPlace = earlier?.handovers.find((handover) => handover.latitude);
  return {
    basket,
    inbound: methodOf("inbound"),
    return_trip: methodOf("return"),
    place: earlierPlace
      ? {
          phone: earlierPlace.phone,
          address: earlierPlace.address,
          landmark: earlierPlace.landmark,
          latitude: earlierPlace.latitude ?? "",
          longitude: earlierPlace.longitude ?? "",
        }
      : emptyPlace(userPhone),
    is_same_place: true,
    return_place: emptyPlace(userPhone),
    label: "",
    scheduled_date: laundry.dates[0] ?? "",
    is_express: false,
  };
}

export function toQuoteRequest(laundry: Laundry, values: BookingValues): QuoteRequest {
  const { second } = neededPlaces(values);
  const choice = (method: HandoverMethod, where: RiderPlace) => ({
    method,
    place: needsRider(method) ? where : null,
  });
  return {
    branch: laundry.id,
    scheduled_date: values.scheduled_date,
    is_express: values.is_express,
    lines: Object.entries(values.basket).flatMap(([service, garments]) =>
      Object.entries(garments).flatMap(([garment_type, quantity]) =>
        quantity ? [{ service, garment_type, quantity }] : [],
      ),
    ),
    inbound: choice(values.inbound, values.place),
    return_trip: choice(values.return_trip, second ? values.return_place : values.place),
  };
}
