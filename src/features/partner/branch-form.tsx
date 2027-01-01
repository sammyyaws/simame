"use client";

import { object, string } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { CheckboxField, MoneyField, SelectField, TextField } from "@/components/forms/fields";
import { LocationFields } from "@/components/forms/location-fields";
import { QueryState } from "@/components/ui/query-state";
import { text } from "@/content";
import { useCountries } from "@/features/locations/api";
import { fromInput, toInput } from "@/lib/money";
import type { Branch } from "@/lib/types";
import {
  latitude,
  longitude,
  optionalMoney,
  phone,
  requiredText,
  wholeNumber,
} from "@/lib/validation";

import type { BranchDetails } from "./api";
import { useOwnPartner } from "./partner-area";

const copy = text.branches;

const optionalHours = string()
  .trim()
  .test("hours", text.validation.positive, (value) => !value || /^[1-9]\d{0,3}$/.test(value));

const schemaFor = (currency: string) =>
  object({
    name: requiredText,
    phone,
    city: requiredText,
    address: requiredText,
    landmark: requiredText,
    latitude,
    longitude,
    turnaround_hours: wholeNumber(1),
    express_hours: optionalHours,
    partner_delivery_fee: optionalMoney(currency),
  });

/** Numbers are text while someone is typing them. */
type Values = Omit<BranchDetails, "turnaround_hours" | "express_hours" | "partner_delivery_fee"> & {
  turnaround_hours: string;
  express_hours: string;
  partner_delivery_fee: string;
};

const DEFAULT_TURNAROUND_HOURS = "48";

const toValues = (branch: Branch | undefined, defaults: { phone: string; city: string }) => ({
  name: branch?.name ?? "",
  phone: branch?.phone ?? defaults.phone,
  city: branch?.city ?? defaults.city,
  address: branch?.address ?? "",
  landmark: branch?.landmark ?? "",
  latitude: branch?.latitude ?? "",
  longitude: branch?.longitude ?? "",
  is_active: branch?.is_active ?? true,
  offers_self_service: branch?.offers_self_service ?? true,
  offers_partner_rider: branch?.offers_partner_rider ?? false,
  offers_simame_rider: branch?.offers_simame_rider ?? false,
  turnaround_hours: String(branch?.turnaround_hours ?? DEFAULT_TURNAROUND_HOURS),
  express_hours: String(branch?.express_hours ?? ""),
  partner_delivery_fee:
    branch && branch.partner_delivery_fee !== null
      ? toInput(branch.partner_delivery_fee, branch.currency)
      : "",
});

const toDetails = (values: Values, currency: string): BranchDetails => ({
  ...values,
  turnaround_hours: Number(values.turnaround_hours),
  express_hours: values.express_hours ? Number(values.express_hours) : null,
  partner_delivery_fee: fromInput(values.partner_delivery_fee, currency),
});

export function BranchForm({
  branch,
  submitLabel,
  onSubmit,
}: {
  branch?: Branch;
  submitLabel: string;
  onSubmit: (values: BranchDetails) => Promise<unknown>;
}) {
  const partner = useOwnPartner();
  return (
    <QueryState query={useCountries()}>
      {(countries) => {
        const country = countries.find(({ id }) => id === partner.country);
        const currency = country?.currency ?? "";
        const cities = (country?.cities ?? []).filter(
          (city) => city.accepts_partners || city.id === branch?.city,
        );
        const defaults = {
          phone: partner.phone,
          city: cities.length === 1 ? cities[0].id : "",
        };
        return (
          <AppForm<Values>
            initialValues={toValues(branch, defaults)}
            schema={schemaFor(currency)}
            submitLabel={submitLabel}
            onSubmit={(values) => onSubmit(toDetails(values, currency))}
          >
            {(values) => (
              <>
                <TextField name="name" label={copy.name} />
                <TextField name="phone" label={copy.phone} type="tel" />
                <SelectField
                  name="city"
                  label={copy.city}
                  options={cities.map(({ id, name }) => ({ value: id, label: name }))}
                />
                <TextField name="address" label={copy.address} />
                <TextField name="landmark" label={copy.landmark} hint={copy.landmarkHint} />
                <div>
                  <h2 className="text-xl">{copy.locationTitle}</h2>
                  <p className="mt-1 mb-4 text-ink-muted">{copy.locationHelp}</p>
                  <LocationFields start={cities.find(({ id }) => id === values.city)} />
                </div>
                <div>
                  <h2 className="mb-2 text-xl">{copy.handoverTitle}</h2>
                  <CheckboxField name="offers_self_service" label={copy.offersSelf} />
                  <CheckboxField name="offers_simame_rider" label={copy.offersSimame} />
                  <CheckboxField name="offers_partner_rider" label={copy.offersPartner} />
                  {values.offers_partner_rider && (
                    <MoneyField
                      name="partner_delivery_fee"
                      label={copy.partnerFee}
                      hint={copy.partnerFeeHint}
                      currency={currency}
                      className="max-w-60"
                      optional
                    />
                  )}
                </div>
                <h2 className="text-xl">{copy.timesTitle}</h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  <TextField name="turnaround_hours" label={copy.turnaround} inputMode="numeric" />
                  <TextField
                    name="express_hours"
                    label={copy.express}
                    hint={copy.expressHint}
                    inputMode="numeric"
                    optional
                  />
                </div>
                {branch && <CheckboxField name="is_active" label={copy.isActive} />}
              </>
            )}
          </AppForm>
        );
      }}
    </QueryState>
  );
}
