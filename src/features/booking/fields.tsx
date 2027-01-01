"use client";

import { getIn, useField, useFormikContext } from "formik";
import { useState } from "react";
import { LuMinus, LuPlus } from "react-icons/lu";

import { CheckboxField, GroupError, SelectField, TextField } from "@/components/forms/fields";
import { LocationFields } from "@/components/forms/location-fields";
import { Choices } from "@/components/ui/choices";
import { RowList } from "@/components/ui/page";
import { text } from "@/content";
import { useCatalogue } from "@/features/catalogue/api";
import { fill, formatDay } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { Address, HandoverMethod, Laundry } from "@/lib/types";

import { MAX_OF_ONE_ITEM, needsRider, type BookingValues } from "./values";

const copy = text.booking;

function Quantity({ name, item }: { name: string; item: string }) {
  const [{ value }, , { setValue }] = useField<number>(name);
  const button =
    "border-line-strong hover:bg-surface-muted grid size-11 place-items-center rounded-lg border disabled:opacity-40";
  return (
    <div className="flex items-center gap-1">
      <button
        type="button"
        className={button}
        aria-label={fill(copy.removeOne, { item })}
        disabled={value === 0}
        onClick={() => setValue(value - 1)}
      >
        <LuMinus aria-hidden />
      </button>
      <output className="w-9 text-center text-lg font-semibold tabular-nums">{value}</output>
      <button
        type="button"
        className={button}
        aria-label={fill(copy.add, { item })}
        disabled={value >= MAX_OF_ONE_ITEM}
        onClick={() => setValue(value + 1)}
      >
        <LuPlus aria-hidden />
      </button>
    </div>
  );
}

export function BasketFields({ laundry }: { laundry: Laundry }) {
  const catalogue = useCatalogue().data;
  const { values } = useFormikContext<BookingValues>();
  const services =
    catalogue?.services.filter(({ id }) => laundry.prices.some((p) => p.service === id)) ?? [];
  const [chosen, setChosen] = useState("");
  const service = services.find(({ id }) => id === chosen) ?? services[0];
  if (!catalogue || !service) return null;

  return (
    <div className="space-y-4">
      <Choices
        label={text.prices.services}
        value={service.id}
        onChange={setChosen}
        options={services.map(({ id, name }) => {
          const count = Object.values(values.basket[id] ?? {}).reduce((a, b) => a + b, 0);
          return {
            value: id,
            label: name,
            detail: count ? fill(text.orders.items, { count }) : undefined,
          };
        })}
      />
      {service.description && <p className="text-ink-muted">{service.description}</p>}
      <RowList>
        {catalogue.garment_types.map((garment) => {
          const price = laundry.prices.find(
            (p) => p.service === service.id && p.garment_type === garment.id,
          );
          if (!price) return null;
          return (
            <li key={garment.id} className="flex items-center justify-between gap-4 px-4 py-2">
              <span>
                {garment.name}
                <span className="block text-ink-muted">
                  {formatMoney(price.amount, laundry.currency)}
                </span>
              </span>
              <Quantity name={`basket.${service.id}.${garment.id}`} item={garment.name} />
            </li>
          );
        })}
      </RowList>
      <GroupError name="basket" />
    </div>
  );
}

export function HandoverFields({ laundry }: { laundry: Laundry }) {
  const { values, setValues } = useFormikContext<BookingValues>();
  const options = (self: string) =>
    laundry.delivery.map(({ method, fee }) => ({
      value: method,
      label: {
        self_service: self,
        partner_rider: copy.partnerRider,
        simame_rider: copy.simameRider,
      }[method],
      detail:
        method === "self_service"
          ? copy.free
          : fee === null
            ? copy.feeByDistance
            : fill(copy.tripFee, { amount: formatMoney(fee, laundry.currency) }),
    }));

  /** The same rider service handles both directions, so changing one changes the other. */
  const change = (name: "inbound" | "return_trip") => (method: HandoverMethod) => {
    const other = name === "inbound" ? "return_trip" : "inbound";
    const mustMatch = needsRider(method) && needsRider(values[other]);
    setValues({ ...values, [name]: method, ...(mustMatch && { [other]: method }) });
  };

  return (
    <div className="grid gap-6 sm:grid-cols-2">
      <div>
        <h3 className="mb-2 text-lg">{copy.inbound}</h3>
        <Choices
          label={copy.inbound}
          value={values.inbound}
          onChange={change("inbound")}
          options={options(copy.selfInbound)}
        />
      </div>
      <div>
        <h3 className="mb-2 text-lg">{copy.return}</h3>
        <Choices
          label={copy.return}
          value={values.return_trip}
          onChange={change("return_trip")}
          options={options(copy.selfReturn)}
        />
      </div>
    </div>
  );
}

export function PlaceFields({
  name,
  laundry,
  addresses,
}: {
  name: "place" | "return_place";
  laundry: Laundry;
  addresses: Address[];
}) {
  const { values, setFieldValue } = useFormikContext<BookingValues>();
  const current = getIn(values, name);
  const saved = addresses.find(
    (address) =>
      address.address === current.address &&
      address.latitude === current.latitude &&
      address.longitude === current.longitude,
  );
  return (
    <div className="space-y-5">
      {addresses.length > 0 && (
        <Choices
          label={copy.savedAddress}
          value={saved?.id ?? ""}
          onChange={(id) => {
            const { phone, address, landmark, latitude, longitude } = addresses.find(
              (item) => item.id === id,
            ) ?? { phone: current.phone, address: "", landmark: "", latitude: "", longitude: "" };
            setFieldValue(name, { phone, address, landmark, latitude, longitude });
          }}
          options={[
            ...addresses.map(({ id, label }) => ({ value: id, label })),
            { value: "", label: copy.newAddress },
          ]}
        />
      )}
      <TextField name={`${name}.address`} label={copy.address} autoComplete="street-address" />
      <TextField
        name={`${name}.landmark`}
        label={copy.landmark}
        hint={text.branches.landmarkHint}
      />
      <TextField name={`${name}.phone`} label={copy.phone} type="tel" autoComplete="tel" />
      <div>
        <p className="mb-3 font-semibold">{copy.pin}</p>
        <LocationFields prefix={`${name}.`} start={laundry} />
      </div>
    </div>
  );
}

export const WhenFields = ({ laundry }: { laundry: Laundry }) => (
  <div className="space-y-4">
    <SelectField
      name="scheduled_date"
      label={copy.day}
      className="max-w-sm"
      options={laundry.dates.map((date) => ({ value: date, label: formatDay(date) }))}
    />
    <p className="text-ink-muted">{fill(copy.usual, { hours: laundry.turnaround_hours })}</p>
    {laundry.express_hours && (
      <CheckboxField
        name="is_express"
        label={fill(copy.express, {
          hours: laundry.express_hours,
          amount: formatMoney(laundry.express_charge, laundry.currency),
        })}
      />
    )}
  </div>
);
