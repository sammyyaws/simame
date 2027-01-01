"use client";

import { FieldArray } from "formik";
import { LuPlus, LuTrash2 } from "react-icons/lu";

import {
  CheckboxField,
  GroupError,
  MoneyField,
  SelectField,
  TextField,
} from "@/components/forms/fields";
import { LocationFields } from "@/components/forms/location-fields";
import { Button } from "@/components/ui/button";
import { text } from "@/content";
import type { AdminCountry } from "@/lib/types";

import type { PricingValues } from "./city-values";

const copy = text.cities;

export const CityFields = ({ countries }: { countries: AdminCountry[] }) => (
  <>
    <div className="grid gap-4 sm:grid-cols-2">
      <TextField name="name" label={copy.name} />
      <TextField name="slug" label={copy.slug} hint={copy.slugHint} autoComplete="off" />
      <SelectField
        name="region"
        label={copy.region}
        options={countries.flatMap((country) =>
          country.regions.map(({ id, name }) => ({ value: id, label: `${name}, ${country.name}` })),
        )}
      />
      <TextField name="timezone" label={copy.timezone} hint={copy.timezoneHint} />
    </div>
    <h3 className="text-lg">{copy.centre}</h3>
    <LocationFields />
    <TextField
      name="radius_km"
      label={copy.radius}
      hint={copy.radiusHint}
      inputMode="decimal"
      className="max-w-60"
    />
    <div>
      <CheckboxField name="accepts_partners" label={copy.acceptsPartners} />
      <CheckboxField name="accepts_orders" label={copy.acceptsOrders} />
    </div>
  </>
);

export const PricingFields = ({
  bands,
  currency,
  prefix = "",
}: {
  /** Where the values sit in the form, for example "pricing.". */
  prefix?: string;
  bands: PricingValues["distance_bands"];
  currency: string;
}) => (
  <>
    <FieldArray name={`${prefix}distance_bands`}>
      {({ push, remove }) => (
        <div className="space-y-4">
          {bands.map((_, index) => (
            <div key={index} className="grid grid-cols-[1fr_1fr_auto] items-start gap-3">
              <TextField
                name={`${prefix}distance_bands.${index}.up_to_km`}
                label={copy.upTo}
                inputMode="decimal"
              />
              <MoneyField
                name={`${prefix}distance_bands.${index}.fee`}
                label={copy.fee}
                currency={currency}
              />
              <Button
                variant="outline"
                className="mt-7"
                aria-label={text.common.remove}
                disabled={bands.length === 1}
                onClick={() => remove(index)}
              >
                <LuTrash2 aria-hidden />
              </Button>
            </div>
          ))}
          <GroupError name={`${prefix}distance_bands`} />
          <Button variant="outline" onClick={() => push({ up_to_km: "", fee: "" })}>
            <LuPlus aria-hidden />
            {copy.addBand}
          </Button>
        </div>
      )}
    </FieldArray>
    <div className="grid gap-4 sm:grid-cols-2">
      <MoneyField name={`${prefix}minimum_order`} label={copy.minimumOrder} currency={currency} />
      <MoneyField
        name={`${prefix}compensation_cap`}
        label={copy.compensationCap}
        currency={currency}
      />
      <MoneyField name={`${prefix}express_charge`} label={copy.expressCharge} currency={currency} />
      <TextField
        name={`${prefix}road_factor`}
        label={copy.roadFactor}
        hint={copy.roadFactorHint}
        inputMode="decimal"
      />
      <TextField
        name={`${prefix}rider_commission_rate`}
        label={copy.riderCommission}
        inputMode="decimal"
      />
    </div>
  </>
);
