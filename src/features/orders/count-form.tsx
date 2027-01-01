"use client";

import { FieldArray } from "formik";
import type { ReactNode } from "react";
import { LuPlus, LuTrash2 } from "react-icons/lu";
import { array, lazy, object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField, TextAreaField, TextField, type Option } from "@/components/forms/fields";
import { Button } from "@/components/ui/button";
import { text } from "@/content";
import { fill } from "@/lib/format";
import type { Order } from "@/lib/types";
import { requiredText, wholeNumber } from "@/lib/validation";

const copy = text.partnerOrders;

type Values = {
  counts: Record<string, string>;
  extras: { item: string; quantity: string }[];
  note: string;
};

export type CountBody = {
  counts: { item: string; quantity: number }[];
  extras: { service: string; garment_type: string; quantity: number }[];
  note: string;
};

const schema = lazy(({ counts }: Values) =>
  object({
    counts: object(Object.fromEntries(Object.keys(counts).map((id) => [id, wholeNumber(0)]))),
    extras: array().of(object({ item: requiredText, quantity: wholeNumber(1) })),
  }),
);

/** An extra item's value joins the service and the garment. */
export const extraValue = (service: string, garment: string) => `${service} ${garment}`;

const toBody = ({ counts, extras, note }: Values): CountBody => ({
  note,
  counts: Object.entries(counts).map(([item, count]) => ({ item, quantity: Number(count) })),
  extras: extras.map(({ item, quantity }) => {
    const [service, garment_type] = item.split(" ");
    return { service, garment_type, quantity: Number(quantity) };
  }),
});

/** Counting every line, for the laundry and for an administrator who decides. */
export function CountForm({
  order,
  submitLabel,
  extraOptions = [],
  isPrefilled,
  children,
  onSubmit,
}: {
  order: Order;
  submitLabel: string;
  /** Items that can be added when they were not ordered. */
  extraOptions?: Option[];
  /** Start from the last count, to correct it. A first count starts empty on purpose. */
  isPrefilled?: boolean;
  children?: ReactNode;
  onSubmit: (body: CountBody) => Promise<unknown>;
}) {
  return (
    <AppForm<Values>
      initialValues={{
        counts: Object.fromEntries(
          order.items.map((item) => [
            item.id,
            isPrefilled && item.counted_quantity !== null ? String(item.counted_quantity) : "",
          ]),
        ),
        extras: [],
        note: "",
      }}
      schema={schema}
      submitLabel={submitLabel}
      onSubmit={(values) => onSubmit(toBody(values))}
    >
      {({ extras }) => (
        <>
          {order.items.map((item) => (
            <TextField
              key={item.id}
              name={`counts.${item.id}`}
              label={fill(copy.countOf, {
                item: `${item.garment_name}, ${item.service_name}`,
                count: item.quantity,
              })}
              inputMode="numeric"
              autoComplete="off"
              className="max-w-sm"
            />
          ))}
          {extraOptions.length > 0 && (
            <FieldArray name="extras">
              {({ push, remove }) => (
                <div className="space-y-4">
                  {extras.length > 0 && <h3 className="text-lg">{copy.extraTitle}</h3>}
                  {extras.map((_, index) => (
                    <div key={index} className="grid grid-cols-[1fr_6rem_auto] items-start gap-3">
                      <SelectField
                        name={`extras.${index}.item`}
                        label={copy.extraItem}
                        options={extraOptions}
                      />
                      <TextField
                        name={`extras.${index}.quantity`}
                        label={copy.extraCount}
                        inputMode="numeric"
                      />
                      <Button
                        variant="outline"
                        className="mt-7"
                        aria-label={text.common.remove}
                        onClick={() => remove(index)}
                      >
                        <LuTrash2 aria-hidden />
                      </Button>
                    </div>
                  ))}
                  <Button variant="outline" onClick={() => push({ item: "", quantity: "" })}>
                    <LuPlus aria-hidden />
                    {copy.addExtra}
                  </Button>
                </div>
              )}
            </FieldArray>
          )}
          {children}
          <TextAreaField name="note" label={copy.note} optional />
        </>
      )}
    </AppForm>
  );
}
