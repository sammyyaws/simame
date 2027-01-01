"use client";

import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextField } from "@/components/forms/fields";
import { Badge } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { PageHeader, RowList, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { text } from "@/content";
import { errorMessage } from "@/lib/errors";
import { fill } from "@/lib/format";
import type { CatalogueItem } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText, slug } from "@/lib/validation";
import { useAppDispatch } from "@/store";
import { notify } from "@/store/notices";

import { useAddCatalogueItem, useAdminCatalogue, useSwitchCatalogueItem } from "./api";

const copy = text.catalogue;
const schema = object({ name: requiredText, slug });

function ItemRow({ item, endpoint }: { item: CatalogueItem; endpoint: string }) {
  const change = useSwitchCatalogueItem(endpoint);
  const dispatch = useAppDispatch();
  return (
    <li className="flex items-center justify-between gap-4 px-4 py-2">
      <div className="min-w-0">
        <p className="flex flex-wrap items-center gap-2 font-semibold">
          {item.name}
          {!item.is_active && <Badge>{text.common.off}</Badge>}
        </p>
        {item.description && <p className="text-ink-muted">{item.description}</p>}
      </div>
      <Button
        variant="plain"
        className="shrink-0"
        busy={change.isPending}
        onClick={() =>
          change.mutate(
            { id: item.id, is_active: !item.is_active },
            { onError: (error) => dispatch(notify(errorMessage(error), "danger")) },
          )
        }
      >
        {item.is_active ? copy.switchOff : copy.switchOn}
        <span className="sr-only">: {item.name}</span>
      </Button>
    </li>
  );
}

function AddItem({
  endpoint,
  label,
  position,
  hasDescription,
}: {
  endpoint: string;
  label: string;
  position: number;
  hasDescription?: boolean;
}) {
  const add = useAddCatalogueItem(endpoint);
  const saved = useSaved();
  return (
    <AppForm
      key={position} // A new item changes the position, which also clears the form.
      initialValues={{ name: "", slug: "", ...(hasDescription && { description: "" }) }}
      schema={schema}
      submitLabel={label}
      onSubmit={async (values) => {
        await add.mutateAsync({ ...values, position });
        saved(fill(copy.added, { name: values.name }));
      }}
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField name="name" label={copy.name} autoComplete="off" />
        <TextField name="slug" label={copy.slug} autoComplete="off" />
      </div>
      {hasDescription && <TextField name="description" label={copy.description} optional />}
    </AppForm>
  );
}

function ItemList({
  title,
  endpoint,
  addLabel,
  hasDescription,
}: {
  title: string;
  endpoint: string;
  addLabel: string;
  hasDescription?: boolean;
}) {
  return (
    <Section title={title}>
      <QueryState query={useAdminCatalogue(endpoint)}>
        {(items) => (
          <div className="space-y-6">
            <RowList>
              {items.map((item) => (
                <ItemRow key={item.id} item={item} endpoint={endpoint} />
              ))}
            </RowList>
            <AddItem
              endpoint={endpoint}
              label={addLabel}
              hasDescription={hasDescription}
              position={Math.max(0, ...items.map((item) => item.position)) + 1}
            />
          </div>
        )}
      </QueryState>
    </Section>
  );
}

export const CatalogueEditor = () => (
  <div className="max-w-xl">
    <PageHeader title={copy.title} intro={copy.intro} />
    <ItemList
      title={copy.services}
      endpoint={endpoints.adminServices}
      addLabel={copy.addService}
      hasDescription
    />
    <ItemList
      title={copy.garments}
      endpoint={endpoints.adminGarmentTypes}
      addLabel={copy.addGarment}
    />
  </div>
);
