"use client";

import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField, TextField } from "@/components/forms/fields";
import { QueryState } from "@/components/ui/query-state";
import { text } from "@/content";
import { useCountries } from "@/features/locations/api";
import type { Partner } from "@/lib/types";
import { optionalEmail, phone, requiredText } from "@/lib/validation";

import type { PartnerDetails } from "./api";

const copy = text.partner;

const schema = object({
  name: requiredText,
  phone,
  email: optionalEmail,
  country: requiredText,
});

export function PartnerDetailsForm({
  partner,
  submitLabel,
  disabled,
  onSubmit,
}: {
  partner?: Partner;
  submitLabel: string;
  disabled?: boolean;
  onSubmit: (values: PartnerDetails) => Promise<unknown>;
}) {
  return (
    <QueryState query={useCountries()}>
      {(countries) => (
        <AppForm<PartnerDetails>
          initialValues={{
            name: partner?.name ?? "",
            phone: partner?.phone ?? "",
            email: partner?.email ?? "",
            country: partner?.country ?? (countries.length === 1 ? countries[0].id : ""),
          }}
          schema={schema}
          submitLabel={submitLabel}
          disabled={disabled}
          onSubmit={onSubmit}
        >
          <TextField name="name" label={copy.name} autoComplete="organization" />
          <TextField name="phone" label={copy.phone} type="tel" autoComplete="tel" />
          <TextField name="email" label={copy.email} type="email" autoComplete="email" optional />
          <SelectField
            name="country"
            label={copy.country}
            options={countries.map(({ id, name }) => ({ value: id, label: name }))}
          />
        </AppForm>
      )}
    </QueryState>
  );
}
