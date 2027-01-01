"use client";

import { useState } from "react";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { MoneyField } from "@/components/forms/fields";
import { RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { text } from "@/content";
import { useCatalogue } from "@/features/catalogue/api";
import { cx } from "@/lib/cx";
import { fill } from "@/lib/format";
import { fromInput, toInput } from "@/lib/money";
import type { Catalogue, PriceList } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { optionalPrice } from "@/lib/validation";

import { usePrices, useSetPrices } from "./api";
import { useCurrentBranch } from "./branch-pages";

const copy = text.prices;

/** Amounts as typed, by service and then garment. Empty means "not offered". */
type Values = Record<string, Record<string, string>>;

const byItem = <T,>({ services, garment_types }: Catalogue, value: (s: string, g: string) => T) =>
  Object.fromEntries(
    services.map((service) => [
      service.id,
      Object.fromEntries(
        garment_types.map((garment) => [garment.id, value(service.id, garment.id)]),
      ),
    ]),
  );

function PriceGrid({ catalogue, list }: { catalogue: Catalogue; list: PriceList }) {
  const branch = useCurrentBranch();
  const setPrices = useSetPrices(branch.id);
  const saved = useSaved();
  const [current, setCurrent] = useState(catalogue.services[0]?.id);
  const { currency } = list;

  const schema = object(
    Object.fromEntries(
      Object.entries(byItem(catalogue, () => optionalPrice(currency))).map(([id, garments]) => [
        id,
        object(garments),
      ]),
    ),
  );

  return (
    <AppForm<Values>
      initialValues={byItem(catalogue, (service, garment) => {
        const price = list.prices.find((p) => p.service === service && p.garment_type === garment);
        return price ? toInput(price.amount, currency) : "";
      })}
      schema={schema}
      submitLabel={text.common.save}
      onSubmit={async (values) => {
        const prices = Object.entries(values).flatMap(([service, garments]) =>
          Object.entries(garments).flatMap(([garment_type, typed]) => {
            const amount = fromInput(typed, currency);
            return amount ? [{ service, garment_type, amount }] : [];
          }),
        );
        await setPrices.mutateAsync(prices);
        saved();
      }}
    >
      {(values, errors) => (
        <>
          <div role="group" aria-label={copy.services} className="flex flex-wrap gap-2">
            {catalogue.services.map((service) => {
              const isCurrent = service.id === current;
              const count = Object.values(values[service.id]).filter(Boolean).length;
              return (
                <button
                  key={service.id}
                  type="button"
                  aria-pressed={isCurrent}
                  onClick={() => setCurrent(service.id)}
                  className={cx(
                    "min-h-11 rounded-lg border px-4 py-1 text-left font-semibold",
                    isCurrent
                      ? "border-primary bg-primary text-on-primary"
                      : "border-line-strong hover:bg-surface-muted",
                  )}
                >
                  {service.name}
                  <span className="block text-sm font-normal">
                    {errors[service.id] ? copy.check : fill(copy.count, { count })}
                  </span>
                </button>
              );
            })}
          </div>
          <RowList>
            {catalogue.garment_types.map((garment) => (
              <li
                key={garment.id}
                className="grid grid-cols-[1fr_9.5rem] items-center gap-4 px-4 py-2"
              >
                <span aria-hidden>{garment.name}</span>
                <MoneyField
                  key={current}
                  hideLabel
                  name={`${current}.${garment.id}`}
                  currency={currency}
                  label={fill(copy.priceFor, {
                    garment: garment.name,
                    service: catalogue.services.find(({ id }) => id === current)?.name ?? "",
                  })}
                />
              </li>
            ))}
          </RowList>
        </>
      )}
    </AppForm>
  );
}

export function PricesForm() {
  const branch = useCurrentBranch();
  const prices = usePrices(branch.id);
  const catalogue = useCatalogue();
  return (
    <div className="max-w-xl">
      <p className="mb-6 text-ink-muted">{copy.help}</p>
      <QueryState query={catalogue}>
        {(items) => (
          <QueryState query={prices}>
            {(list) => <PriceGrid catalogue={items} list={list} />}
          </QueryState>
        )}
      </QueryState>
    </div>
  );
}
