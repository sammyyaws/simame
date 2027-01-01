import { env } from "@/config/env";

/** Shown in the city's time zone when one is given, otherwise in the reader's own. */
export const formatDate = (iso: string, timeZone?: string) =>
  new Intl.DateTimeFormat(env.locale, { dateStyle: "medium", timeStyle: "short", timeZone }).format(
    new Date(iso),
  );

/** A calendar date without a time, such as "2027-01-04". */
export const formatDay = (date: string) =>
  new Intl.DateTimeFormat(env.locale, {
    weekday: "long",
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  }).format(new Date(`${date}T00:00:00Z`));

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
