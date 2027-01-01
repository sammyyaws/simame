"use client";

import { useParams, useRouter } from "next/navigation";
import { useState, type ChangeEvent } from "react";
import { LuPlus } from "react-icons/lu";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { CheckboxField, SelectField, TextField } from "@/components/forms/fields";
import { PayoutFields } from "@/components/forms/payout-fields";
import { ActionButton } from "@/components/ui/action-button";
import { Badge, type Tone } from "@/components/ui/alert";
import { ButtonLink } from "@/components/ui/button";
import { LinkRow } from "@/components/ui/line-row";
import { Pager } from "@/components/ui/pager";
import { PageHeader, RowList, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { useCountries } from "@/features/locations/api";
import { errorMessage } from "@/lib/errors";
import type { Rider, RiderFile, RiderStatus } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { phone, requiredText } from "@/lib/validation";
import { useAppDispatch } from "@/store";
import { notify } from "@/store/notices";

import { riderFileBody, useAdminChange, useRider, useRiders } from "./operations-api";

const copy = text.riders;
const tones: Record<RiderStatus, Tone> = {
  pending: "warning",
  approved: "success",
  suspended: "danger",
};
const FILES: RiderFile[] = ["id_document", "agreement"];

const StatusBadge = ({ status }: Pick<Rider, "status">) => (
  <Badge tone={tones[status]}>{copy.statuses[status]}</Badge>
);

export function RiderList() {
  const [page, setPage] = useState(1);
  return (
    <>
      <PageHeader
        title={copy.title}
        aside={
          <ButtonLink href={routes.adminNewRider}>
            <LuPlus aria-hidden />
            {copy.add}
          </ButtonLink>
        }
      />
      <QueryState query={useRiders({ page: String(page) })}>
        {(data) =>
          data.results.length ? (
            <>
              <RowList>
                {data.results.map((rider) => (
                  <LinkRow key={rider.id} href={routes.adminRider(rider.id)}>
                    <p className="flex flex-wrap items-center gap-2 font-semibold">
                      {rider.name} <StatusBadge status={rider.status} />
                    </p>
                    <p className="text-ink-muted">
                      {rider.phone}, {rider.city_name}
                    </p>
                  </LinkRow>
                ))}
              </RowList>
              <Pager data={data} page={page} onChange={setPage} />
            </>
          ) : (
            <p className="text-ink-muted">{copy.empty}</p>
          )
        }
      </QueryState>
    </>
  );
}

const fields = [
  "name",
  "phone",
  "city",
  "guarantor_name",
  "guarantor_phone",
  "payout_network",
  "payout_number",
  "payout_name",
] as const;
type RiderValues = Pick<Rider, (typeof fields)[number] | "allows_recovery">;

function RiderForm({
  rider,
  submitLabel,
  onSubmit,
}: {
  rider?: Rider;
  submitLabel: string;
  onSubmit: (values: RiderValues) => Promise<unknown>;
}) {
  const cities = useCountries().data?.flatMap((country) => country.cities) ?? [];
  const texts = Object.fromEntries(fields.map((name) => [name, rider?.[name] ?? ""]));
  return (
    <div className="max-w-lg">
      <AppForm<RiderValues>
        initialValues={
          { ...texts, allows_recovery: rider?.allows_recovery ?? false } as RiderValues
        }
        schema={object({
          name: requiredText,
          phone,
          city: requiredText,
          guarantor_name: requiredText,
          guarantor_phone: phone,
        })}
        submitLabel={submitLabel}
        onSubmit={onSubmit}
      >
        <TextField name="name" label={copy.name} autoComplete="off" />
        <TextField name="phone" label={copy.phone} type="tel" autoComplete="off" />
        <SelectField
          name="city"
          label={copy.city}
          options={cities.map(({ id, name }) => ({ value: id, label: name }))}
        />
        <TextField name="guarantor_name" label={copy.guarantorName} autoComplete="off" />
        <TextField
          name="guarantor_phone"
          label={copy.guarantorPhone}
          type="tel"
          autoComplete="off"
        />
        <CheckboxField name="allows_recovery" label={copy.allowsRecovery} />
        <h2 className="text-xl">{copy.payout}</h2>
        <PayoutFields />
      </AppForm>
    </div>
  );
}

export function NewRider() {
  const change = useAdminChange<Rider>();
  const router = useRouter();
  const saved = useSaved();
  return (
    <>
      <PageHeader title={copy.add} />
      <RiderForm
        submitLabel={copy.add}
        onSubmit={async (body) => {
          const rider = await change.mutateAsync({ path: endpoints.adminRiders, body });
          saved(copy.added);
          router.push(routes.adminRider(rider.id));
        }}
      />
    </>
  );
}

function FileRow({ rider, kind }: { rider: Rider; kind: RiderFile }) {
  const change = useAdminChange();
  const saved = useSaved();
  const dispatch = useAppDispatch();
  const url = rider.files[kind];
  const send = ({ target }: ChangeEvent<HTMLInputElement>) => {
    const file = target.files?.[0];
    target.value = "";
    if (!file) return;
    change.mutate(
      { path: `${endpoints.adminRiders}${rider.id}/files/`, body: riderFileBody(kind, file) },
      {
        onSuccess: () => saved(copy.fileSaved),
        onError: (error) => dispatch(notify(errorMessage(error), "danger")),
      },
    );
  };
  return (
    <li className="flex flex-wrap items-center justify-between gap-4 p-4">
      <div>
        <p className="font-semibold">{copy.files[kind]}</p>
        {url ? (
          <a href={url} className="font-semibold text-primary underline underline-offset-4">
            {text.common.openFile}
          </a>
        ) : (
          <p className="text-ink-muted">{text.documents.notSent}</p>
        )}
      </div>
      <label className="inline-flex min-h-11 cursor-pointer items-center rounded-lg border border-line-strong px-5 font-semibold hover:bg-surface-muted has-focus-visible:outline-3 has-focus-visible:outline-primary">
        {change.isPending
          ? text.documents.uploading
          : url
            ? text.documents.replace
            : text.documents.upload}
        <span className="sr-only">: {copy.files[kind]}</span>
        <input type="file" className="sr-only" accept=".pdf,.jpg,.jpeg,.png" onChange={send} />
      </label>
    </li>
  );
}

export function RiderPage() {
  const { id } = useParams<{ id: string }>();
  const change = useAdminChange();
  const saved = useSaved();
  const path = `${endpoints.adminRiders}${id}/`;
  return (
    <QueryState query={useRider(id)}>
      {(rider) => {
        const next: RiderStatus = rider.status === "approved" ? "suspended" : "approved";
        return (
          <>
            <PageHeader title={rider.name} aside={<StatusBadge status={rider.status} />} />
            <RowList>
              {FILES.map((kind) => (
                <FileRow key={kind} rider={rider} kind={kind} />
              ))}
            </RowList>
            <ActionButton
              className="mt-6 mb-8"
              variant={next === "approved" ? "primary" : "danger"}
              run={() => change.mutateAsync({ path: `${path}status/`, body: { status: next } })}
              done={copy.statusChanged}
            >
              {next === "approved" ? copy.approve : copy.suspend}
            </ActionButton>
            <Section title={text.partner.nav.details}>
              <RiderForm
                rider={rider}
                submitLabel={text.common.save}
                onSubmit={(body) =>
                  change.mutateAsync({ path, body, method: "PATCH" }).then(() => saved())
                }
              />
            </Section>
          </>
        );
      }}
    </QueryState>
  );
}
