"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useState } from "react";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextField } from "@/components/forms/fields";
import { ReasonForm } from "@/components/forms/reason-form";
import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { Disclosure } from "@/components/ui/disclosure";
import { PageHeader, Section } from "@/components/ui/page";
import { PhotoButton } from "@/components/ui/photo-button";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { text } from "@/content";
import { PhoneLink } from "@/features/orders/order-parts";
import { api } from "@/lib/api";
import { fill, formatDay } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { Trip, TripAction } from "@/lib/types";
import { requiredText, wholeNumber } from "@/lib/validation";

const copy = text.trip;
const link = "text-primary font-semibold underline underline-offset-4";

type Stop = { title: string; lines: string[]; phone: string; mapLink: string };

const StopCard = ({ stop }: { stop: Stop }) => (
  <Section title={stop.title}>
    {stop.lines.filter(Boolean).map((line) => (
      <p key={line}>{line}</p>
    ))}
    <p className="mt-2 flex flex-wrap gap-x-6 gap-y-2">
      <a href={stop.mapLink} target="_blank" rel="noreferrer" className={link}>
        {text.orders.directions}
      </a>
      <PhoneLink phone={stop.phone} />
    </p>
  </Section>
);

function Steps({
  trip,
  act,
  sendPhoto,
}: {
  trip: Trip;
  act: (action: TripAction, details?: object) => Promise<unknown>;
  sendPhoto: (file: File) => Promise<unknown>;
}) {
  const can = (action: TripAction) => trip.actions.includes(action);
  if (trip.needs_photo)
    return (
      <Alert>
        <p className="mb-3 font-semibold">{copy.photoFirst}</p>
        <PhotoButton onSend={sendPhoto} />
      </Alert>
    );
  return (
    <div className="space-y-4">
      {(["accept", "start", "hand_over"] as const).filter(can).map((action) => (
        <ActionButton key={action} className="w-full sm:w-auto" run={() => act(action)}>
          {copy[action]}
        </ActionButton>
      ))}
      {can("collect") && (
        <AppForm
          initialValues={{ item_count: "", seal_tag: "" }}
          schema={object({ item_count: wholeNumber(1), seal_tag: requiredText })}
          submitLabel={copy.collect}
          onSubmit={(values) =>
            act("collect", { ...values, item_count: Number(values.item_count) })
          }
        >
          <TextField name="item_count" label={copy.itemCount} inputMode="numeric" />
          <TextField name="seal_tag" label={copy.sealTag} autoComplete="off" />
        </AppForm>
      )}
      {can("decline") && (
        <ActionButton variant="plain" run={() => act("decline")}>
          {copy.decline}
        </ActionButton>
      )}
    </div>
  );
}

/** Opened from the secret link in the rider's SMS. No account is needed. */
export function TripPage() {
  const { token } = useParams<{ token: string }>();
  const client = useQueryClient();
  const [isOver, setIsOver] = useState(false);
  const key = ["trip", token];
  const url = endpoints.trip(token);
  const query = useQuery({ queryKey: key, queryFn: () => api<Trip>(url), enabled: !isOver });
  const update = useMutation({
    mutationFn: (body: object) =>
      api<{ is_over: boolean; trip: Trip | null }>(`${url}status/`, { method: "POST", body }),
    onSuccess: (result) => {
      if (result.is_over) setIsOver(true);
      else client.setQueryData(key, result.trip);
    },
  });
  const photo = useMutation({
    mutationFn: (file: File) => {
      const body = new FormData();
      body.set("file", file);
      return api(`${url}photos/`, { method: "POST", body });
    },
    onSuccess: () => client.invalidateQueries({ queryKey: key }),
  });

  if (isOver) return <PageHeader title={copy.over} intro={copy.overHelp} />;
  return (
    <QueryState query={query}>
      {(trip) => {
        const laundry: Stop = {
          title: copy.laundry,
          lines: [trip.laundry.name, trip.laundry.address, trip.laundry.landmark],
          phone: trip.laundry.phone,
          mapLink: trip.laundry.map_link,
        };
        const customer: Stop | null = trip.customer && {
          title: copy.customer,
          lines: [trip.customer.name, trip.customer.address, trip.customer.landmark],
          phone: trip.customer.phone,
          mapLink: trip.customer.map_link,
        };
        const isInbound = trip.direction === "inbound";
        const stops = isInbound ? [customer, laundry] : [laundry, customer];
        const act = (action: TripAction, details = {}) =>
          update.mutateAsync({ action, ...details });
        return (
          <>
            <PageHeader
              title={fill(copy.earn, { amount: formatMoney(trip.rider_pay, trip.currency) })}
              intro={`${fill(copy.title, { code: trip.code })}. ${fill(copy.day, { date: formatDay(trip.scheduled_date) })}. ${fill(copy.distance, { km: Number(trip.distance_km) })}.`}
            />
            <p className="mb-6">{isInbound ? copy.toLaundry : copy.toCustomer}</p>
            <div className="mb-8">
              <Steps trip={trip} act={act} sendPhoto={(file) => photo.mutateAsync(file)} />
            </div>
            {!customer && <p className="mb-6 text-ink-muted">{copy.customerHidden}</p>}
            {stops.map((stop) => stop && <StopCard key={stop.title} stop={stop} />)}
            {trip.actions.includes("fail") && (isInbound ? trip.status === "started" : true) && (
              <Disclosure label={copy.fail}>
                <p className="mb-4">{fill(copy.wait, { minutes: trip.wait_minutes })}</p>
                <ReasonForm
                  label={copy.failReason}
                  submitLabel={copy.fail}
                  onSubmit={(reason) => act("fail", { reason })}
                />
              </Disclosure>
            )}
          </>
        );
      }}
    </QueryState>
  );
}
