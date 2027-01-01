import { env } from "@/config/env";

export const formatDate = (iso: string) =>
  new Intl.DateTimeFormat(env.locale, { dateStyle: "medium", timeStyle: "short" }).format(
    new Date(iso),
  );

/** Monday is 0, as in the API. 1 January 2024 was a Monday. */
export const weekdayName = (weekday: number) =>
  new Intl.DateTimeFormat(env.locale, { weekday: "long", timeZone: "UTC" }).format(
    Date.UTC(2024, 0, 1 + weekday),
  );

export const formatList = (items: string[]) =>
  new Intl.ListFormat(env.locale, { type: "conjunction" }).format(items);

export const mapLink = (latitude: string, longitude: string) =>
  env.mapLink
    .replace("{latitude}", encodeURIComponent(latitude))
    .replace("{longitude}", encodeURIComponent(longitude));

/** "Up to {km} km" + { km: 5 } gives "Up to 5 km". */
export const fill = (template: string, values: Record<string, string | number>) =>
  template.replace(/\{(\w+)\}/g, (match, name) => String(values[name] ?? match));
