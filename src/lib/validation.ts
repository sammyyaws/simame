import { string } from "yup";

import { text } from "@/content";

import { fromInput } from "./money";

/** Small building blocks shared by every form schema. The API checks everything again. */
const copy = text.validation;

const isNumber = (value: unknown, min: number, max: number, maxDecimals = 6) => {
  const pattern = new RegExp(`^-?\\d+(\\.\\d{1,${maxDecimals}})?$`);
  const written = String(value ?? "").trim();
  return pattern.test(written) && Number(written) >= min && Number(written) <= max;
};

export const isLatitude = (value: unknown) => isNumber(value, -90, 90);
export const isLongitude = (value: unknown) => isNumber(value, -180, 180);

const check = (message: string, test: (value: unknown) => boolean) =>
  string()
    .trim()
    .required(copy.required)
    .test("valid", message, (value) => !value || test(value));

export const requiredText = string().trim().required(copy.required);
export const phone = string().trim().required(copy.phone);
export const optionalEmail = string().trim().email(copy.email);
export const slug = check(copy.slug, (value) => /^[a-z0-9]+(-[a-z0-9]+)*$/.test(String(value)));
export const latitude = check(copy.latitude, isLatitude);
export const longitude = check(copy.longitude, isLongitude);
export const percentage = check(copy.percentage, (value) => isNumber(value, 0, 100, 2));
export const positiveNumber = (decimals: number) =>
  check(copy.positive, (value) => isNumber(value, 10 ** -decimals, 999, decimals));
export const wholeNumber = (min: number) =>
  check(
    min > 0 ? copy.positive : copy.whole,
    (value) => isNumber(value, min, 10000, 1) && Number.isInteger(Number(value)),
  );

export const money = (currency: string) =>
  check(copy.money, (value) => fromInput(String(value), currency) !== null);

/** Empty, or an amount that may be zero. */
export const optionalMoney = (currency: string) =>
  string()
    .trim()
    .test("valid", copy.money, (value) => !value || fromInput(value, currency) !== null);

/** An empty price means "not offered", but zero is never a price. */
export const optionalPrice = (currency: string) =>
  string()
    .trim()
    .test("valid", copy.money, (value) => !value || Boolean(fromInput(value, currency)));
