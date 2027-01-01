"use client";

import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { CheckboxField, SelectField, TextField } from "@/components/forms/fields";
import { LocationFields } from "@/components/forms/location-fields";
import { QueryState } from "@/components/ui/query-state";
import { text } from "@/content";
import { useCountries } from "@/features/locations/api";
import type { Branch } from "@/lib/types";
import { latitude, longitude, phone, requiredText } from "@/lib/validation";

import type { BranchDetails } from "./api";
import { useOwnPartner } from "./partner-area";

const copy = text.branches;

const schema = object({
  name: requiredText,
  phone,
  city: requiredText,
  address: requiredText,
  landmark: requiredText,
  latitude,
  longitude,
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
        const cities = (countries.find(({ id }) => id === partner.country)?.cities ?? []).filter(
          (city) => city.accepts_partners || city.id === branch?.city,
        );
        return (
          <AppForm<BranchDetails>
            initialValues={{
              name: branch?.name ?? "",
              phone: branch?.phone ?? partner.phone,
              city: branch?.city ?? (cities.length === 1 ? cities[0].id : ""),
              address: branch?.address ?? "",
              landmark: branch?.landmark ?? "",
              latitude: branch?.latitude ?? "",
              longitude: branch?.longitude ?? "",
              is_active: branch?.is_active ?? true,
            }}
            schema={schema}
            submitLabel={submitLabel}
            onSubmit={onSubmit}
          >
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
              <LocationFields />
            </div>
            {branch && <CheckboxField name="is_active" label={copy.isActive} />}
          </AppForm>
        );
      }}
    </QueryState>
  );
}
