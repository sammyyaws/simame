import { env } from "@/config/env";

/**
 * The API stores money in the currency's smallest unit (pesewas for GHS).
 * The number of decimals comes from the currency itself, so any currency works.
 */
const formatter = (currency: string) =>
  new Intl.NumberFormat(env.locale, {
    style: "currency",
    currency,
    currencyDisplay: "narrowSymbol",
  });

const decimals = (currency: string) =>
  formatter(currency).resolvedOptions().maximumFractionDigits ?? 2;

export const formatMoney = (amount: number, currency: string) =>
  formatter(currency).format(amount / 10 ** decimals(currency));

export const currencySymbol = (currency: string) =>
  formatter(currency)
    .formatToParts(0)
    .find((part) => part.type === "currency")?.value ?? currency;

export const toInput = (amount: number, currency: string) =>
  (amount / 10 ** decimals(currency)).toFixed(decimals(currency));

/** Returns null when the text is not an amount this currency can hold. */
export function fromInput(value: string | number, currency: string): number | null {
  const digits = decimals(currency);
  const fraction = digits > 0 ? `(\\.\\d{1,${digits}})?` : "";
  const text = String(value).trim();
  if (!new RegExp(`^\\d{1,7}${fraction}$`).test(text)) return null;
  return Math.round(Number(text) * 10 ** digits);
}
