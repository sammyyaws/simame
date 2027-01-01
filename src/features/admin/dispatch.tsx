"use client";

import Link from "next/link";
import { useState } from "react";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField } from "@/components/forms/fields";
import { Badge } from "@/components/ui/alert";
import { Pager } from "@/components/ui/pager";
import { PageHeader, RowList } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { fill, formatDay } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { DispatchLine, Rider } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText } from "@/lib/validation";

import { useAdminChange, useDispatch, useRiders } from "./operations-api";

const copy = text.dispatch;
const ALL_RIDERS = "100";

function TripRow({ trip, riders }: { trip: DispatchLine; riders: Rider[] }) {
  const change = useAdminChange();
  const saved = useSaved();
  const isInbound = trip.direction === "inbound";
  const canAssign = trip.status === "scheduled" || trip.status === "rider_assigned";
  const nearby = riders.filter((rider) => rider.city === trip.branch_city);
  const laundry = `${trip.branch.name}, ${trip.branch.address}`;
  const customer = `${trip.customer_name || text.partnerOrders.noName}, ${trip.address} (${trip.landmark})`;
  return (
    <li className="grid gap-4 p-4 md:grid-cols-[1fr_18rem]">
      <div>
        <p className="flex flex-wrap items-center gap-2 font-semibold">
          <Link
            href={routes.adminOrder(trip.order)}
            className="text-primary underline underline-offset-4"
          >
            {trip.code}
          </Link>
          <Badge tone={trip.status === "failed" ? "danger" : "neutral"}>
            {text.orders.handoverStatuses[trip.status]}
          </Badge>
        </p>
        <p>{formatDay(trip.scheduled_date)}</p>
        <ol className="list-decimal pl-5">
          <li>{isInbound ? customer : laundry}</li>
          <li>{isInbound ? laundry : customer}</li>
        </ol>
        <p className="text-ink-muted">
          {fill(text.trip.distance, { km: Number(trip.distance_km) })},{" "}
          {formatMoney(trip.fee, trip.currency)}
        </p>
        {trip.latest_trip && (
          <p className="text-ink-muted">
            {fill(copy.latest, {
              rider: trip.latest_trip.rider_name,
              status: copy.tripStatuses[trip.latest_trip.status],
            })}
          </p>
        )}
        {trip.status === "failed" && (
          <p className="text-danger">
            {trip.failure_reason} {copy.failed}
          </p>
        )}
      </div>
      {canAssign &&
        (nearby.length ? (
          <AppForm
            initialValues={{ rider: "" }}
            schema={object({ rider: requiredText })}
            submitLabel={trip.status === "scheduled" ? copy.assign : copy.reassign}
            className="space-y-3"
            onSubmit={async (body) => {
              await change.mutateAsync({ path: endpoints.adminAssign(trip.id), body });
              saved(copy.assigned);
            }}
          >
            <SelectField
              name="rider"
              label={copy.rider}
              options={nearby.map(({ id, name }) => ({ value: id, label: name }))}
            />
          </AppForm>
        ) : (
          <p className="font-semibold text-warning">{copy.noRiders}</p>
        ))}
    </li>
  );
}

export function Dispatch() {
  const [page, setPage] = useState(1);
  const riders = useRiders({ status: "approved", page_size: ALL_RIDERS });
  const trips = useDispatch(page);
  return (
    <>
      <PageHeader title={copy.title} intro={copy.intro} />
      <QueryState query={riders}>
        {(approved) => (
          <QueryState query={trips}>
            {(data) =>
              data.results.length ? (
                <>
                  <RowList>
                    {data.results.map((trip) => (
                      <TripRow
                        key={`${trip.id}${trip.status}`}
                        trip={trip}
                        riders={approved.results}
                      />
                    ))}
                  </RowList>
                  <Pager data={data} page={page} onChange={setPage} />
                </>
              ) : (
                <p className="text-ink-muted">{copy.empty}</p>
              )
            }
          </QueryState>
        )}
      </QueryState>
    </>
  );
}
