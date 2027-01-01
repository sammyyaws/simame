"use client";

import { useParams, useRouter } from "next/navigation";
import { lazy, object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField, TextField } from "@/components/forms/fields";
import { PageHeader, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import type { AdminCity, AdminCountry } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText } from "@/lib/validation";

import {
  useAddCity,
  useAddRegion,
  useAdminCity,
  useAdminCountries,
  useUpdateCity,
  useUpdatePricing,
} from "./api";
import { CityFields, PricingFields } from "./city-fields";
import {
  cityShape,
  emptyPricing,
  pricingSchema,
  toCityValues,
  toPricing,
  toPricingValues,
} from "./city-values";

const copy = text.cities;

function AddRegion({ countries }: { countries: AdminCountry[] }) {
  const add = useAddRegion();
  const saved = useSaved();
  return (
    <details className="mt-10">
      <summary className="min-h-11 content-center font-semibold">{copy.newRegion}</summary>
      <div className="mt-4">
        <AppForm
          initialValues={{ country: countries.length === 1 ? countries[0].id : "", name: "" }}
          schema={object({ country: requiredText, name: requiredText })}
          submitLabel={copy.addRegion}
          onSubmit={(values) => add.mutateAsync(values).then(() => saved(copy.regionAdded))}
        >
          <SelectField
            name="country"
            label={copy.country}
            options={countries.map(({ id, name }) => ({ value: id, label: name }))}
          />
          <TextField name="name" label={copy.regionName} />
        </AppForm>
      </div>
    </details>
  );
}

export function NewCity() {
  const add = useAddCity();
  const saved = useSaved();
  const router = useRouter();
  return (
    <div className="max-w-xl">
      <PageHeader title={copy.newTitle} />
      <QueryState query={useAdminCountries()}>
        {(countries) => {
          // Fees are typed in the currency of the chosen region's country.
          const currencyOf = (region: string) =>
            (
              countries.find(({ regions }) => regions.some(({ id }) => id === region)) ??
              countries[0]
            ).currency;
          return (
            <>
              <AppForm
                initialValues={{ ...toCityValues(), pricing: emptyPricing }}
                schema={lazy(({ region }) =>
                  object({ ...cityShape, pricing: pricingSchema(currencyOf(region)) }),
                )}
                submitLabel={copy.add}
                onSubmit={async ({ pricing, ...city }) => {
                  const added = await add.mutateAsync({
                    ...city,
                    pricing: toPricing(pricing, currencyOf(city.region)),
                  });
                  saved(copy.added);
                  router.push(routes.adminCity(added.id));
                }}
              >
                {({ region, pricing }) => (
                  <>
                    <CityFields countries={countries} />
                    <h2 className="text-xl">{copy.pricing}</h2>
                    <PricingFields
                      prefix="pricing."
                      bands={pricing.distance_bands}
                      currency={currencyOf(region)}
                    />
                  </>
                )}
              </AppForm>
              <AddRegion countries={countries} />
            </>
          );
        }}
      </QueryState>
    </div>
  );
}

function EditPricing({ city }: { city: AdminCity }) {
  const update = useUpdatePricing(city.id);
  const saved = useSaved();
  const { currency } = city;
  return (
    <AppForm
      initialValues={toPricingValues(city.pricing, currency)}
      schema={pricingSchema(currency)}
      submitLabel={text.common.save}
      onSubmit={(values) => update.mutateAsync(toPricing(values, currency)).then(() => saved())}
    >
      {(values) => <PricingFields bands={values.distance_bands} currency={currency} />}
    </AppForm>
  );
}

function EditDetails({ city }: { city: AdminCity }) {
  const update = useUpdateCity(city.id);
  const saved = useSaved();
  return (
    <QueryState query={useAdminCountries()}>
      {(countries) => (
        <AppForm
          initialValues={toCityValues(city)}
          schema={object(cityShape)}
          submitLabel={text.common.save}
          onSubmit={(values) => update.mutateAsync(values).then(() => saved())}
        >
          <CityFields countries={countries} />
        </AppForm>
      )}
    </QueryState>
  );
}

export function EditCity() {
  const { id } = useParams<{ id: string }>();
  return (
    <QueryState query={useAdminCity(id)}>
      {(city) => (
        <div className="max-w-xl">
          <PageHeader title={city.name} />
          <Section title={copy.pricing} intro={copy.pricingHelp}>
            <EditPricing city={city} />
          </Section>
          <Section title={copy.details}>
            <EditDetails city={city} />
          </Section>
        </div>
      )}
    </QueryState>
  );
}
