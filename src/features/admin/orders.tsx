"use client";

import { Formik, Form } from "formik";
import { useParams, useRouter, useSearchParams } from "next/navigation";

import { CheckboxField, SelectField, TextField } from "@/components/forms/fields";
import { ReasonForm } from "@/components/forms/reason-form";
import { ActionButton } from "@/components/ui/action-button";
import { Button } from "@/components/ui/button";
import { Disclosure } from "@/components/ui/disclosure";
import { ValueRow } from "@/components/ui/line-row";
import { PageHeader, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { useOrder, useOrderAction } from "@/features/orders/api";
import { ClaimThread } from "@/features/orders/claims";
import { OrderList } from "@/features/orders/order-list";
import {
  ItemsAndPrice,
  PhoneLink,
  Photos,
  PlaceCard,
  Tracking,
} from "@/features/orders/order-parts";
import { OrderBadge } from "@/features/orders/status";
import { fill, formatDate, formatDay } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { AdminOrder } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";

const copy = text.adminOrders;
const UNCOLLECTED_DAYS = "7";
const ALL = "all";

/** The filters live in the address, so a filtered list can be shared or reloaded. */
export function AdminOrders() {
  const params = useSearchParams();
  const router = useRouter();
  const get = (name: string) => params.get(name) ?? "";
  const filters = {
    search: get("search"),
    status: get("status"),
    uncollected_days: get("uncollected_days"),
  };
  return (
    <>
      <PageHeader title={copy.title} />
      <Formik
        initialValues={{
          search: filters.search,
          status: filters.status || ALL,
          is_uncollected: Boolean(filters.uncollected_days),
        }}
        onSubmit={({ search, status, is_uncollected }) => {
          const next = new URLSearchParams();
          if (search.trim()) next.set("search", search.trim());
          if (status !== ALL) next.set("status", status);
          if (is_uncollected) next.set("uncollected_days", UNCOLLECTED_DAYS);
          router.replace(`${routes.adminOrders}?${next}`);
        }}
      >
        <Form className="mb-6 flex flex-wrap items-end gap-4">
          <TextField name="search" label={copy.search} type="search" className="w-full sm:w-72" />
          <SelectField
            name="status"
            label={copy.status}
            options={[
              { value: ALL, label: copy.all },
              ...Object.entries(text.orders.statuses).map(([value, label]) => ({ value, label })),
            ]}
          />
          <CheckboxField name="is_uncollected" label={copy.uncollected} />
          <Button type="submit">{copy.find}</Button>
        </Form>
      </Formik>
      <OrderList
        key={params.toString()}
        viewer="admin"
        filters={filters}
        empty={copy.empty}
        href={routes.adminOrder}
        line={(order) =>
          [order.branch_name, order.customer_name, formatDay(order.scheduled_date)]
            .filter(Boolean)
            .join(", ")
        }
      />
    </>
  );
}

function Money({ order }: { order: AdminOrder }) {
  const money = (amount: number) => formatMoney(amount, order.currency);
  return (
    <>
      <Section title={copy.shares}>
        <dl className="max-w-xl">
          <ValueRow label={copy.shareLaundry} value={money(order.shares.laundry)} />
          <ValueRow label={copy.shareRiders} value={money(order.shares.riders)} />
          <ValueRow label={copy.shareSimame} value={money(order.shares.simame)} />
          {order.amount_due > 0 && (
            <ValueRow isStrong label={text.money.due} value={money(order.amount_due)} />
          )}
        </dl>
      </Section>
      <Section title={copy.payments}>
        <dl className="max-w-xl">
          {order.payments.map((payment) => (
            <div key={payment.id}>
              <ValueRow
                label={
                  <>
                    {copy.paymentStatuses[payment.status]}
                    <span className="block text-sm break-all text-ink-muted">
                      {payment.reference}
                    </span>
                  </>
                }
                value={money(payment.amount)}
              />
              {payment.refunds.map((refund) => (
                <p key={refund.id} className="pl-4 text-ink-muted">
                  {fill(copy.refundLine, { amount: money(refund.amount), reason: refund.reason })}.{" "}
                  {copy.refundStatuses[refund.status]}.
                </p>
              ))}
            </div>
          ))}
        </dl>
      </Section>
    </>
  );
}

const History = ({ order }: { order: AdminOrder }) => (
  <Section title={copy.history}>
    <ul className="max-w-3xl space-y-2">
      {order.events.map((event) => (
        <li
          key={`${event.created_at}${event.record}`}
          className="grid gap-x-4 sm:grid-cols-[11rem_1fr]"
        >
          <span className="text-ink-muted">{formatDate(event.created_at)}</span>
          <span>
            {copy.records[event.record]}: {event.new_status.replaceAll("_", " ")}
            <span className="text-ink-muted">
              , {event.actor_label}
              {event.note && `. ${event.note}`}
            </span>
          </span>
        </li>
      ))}
    </ul>
  </Section>
);

function Actions({ order }: { order: AdminOrder }) {
  const action = useOrderAction("admin", order.id);
  const saved = useSaved();
  const act = async (name: string, body: object) => {
    await action.mutateAsync({ action: name, body });
    saved(copy.done);
  };
  const back = order.handovers.find(({ direction }) => direction === "return");
  const failed = order.handovers.find(({ status }) => status === "failed");
  const withReason = [
    {
      name: "cancel",
      label: copy.cancel,
      isShown: ["awaiting_payment", "confirmed", "choosing_laundry"].includes(order.status),
    },
    { name: "refuse", label: copy.refuse, isShown: order.status === "confirmed" },
    {
      name: "release",
      label: copy.release,
      isShown: order.status === "ready" && !order.finished_at && back?.method === "self_service",
    },
  ].filter(({ isShown }) => isShown);
  if (!withReason.length && !failed) return null;
  return (
    <Section title={copy.actions}>
      <div className="max-w-xl">
        {failed && (
          <ActionButton
            run={() => act("retry", { direction: failed.direction, is_charged: false })}
          >
            {copy.retryFree}
          </ActionButton>
        )}
        {withReason.map(({ name, label }) => (
          <Disclosure key={name} label={label}>
            <ReasonForm
              label={copy.reason}
              submitLabel={label}
              onSubmit={(reason) => act(name, { reason })}
            />
          </Disclosure>
        ))}
      </div>
    </Section>
  );
}

export function AdminOrderPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <QueryState query={useOrder("admin", id)}>
      {(order) => (
        <>
          <PageHeader
            title={fill(text.orders.order, { code: order.code })}
            intro={order.status_reason || order.branch.name}
            aside={<OrderBadge status={order.status} />}
          />
          <Section title={text.partnerOrders.customer}>
            <p>{order.customer_name || text.partnerOrders.noName}</p>
            <PhoneLink phone={order.customer_phone} />
          </Section>
          <Actions order={order} />
          <Tracking order={order} />
          {order.claims.map((claim) => (
            <Section key={claim.id} title={text.claims.yourReport}>
              <ClaimThread claim={claim} currency={order.currency} />
            </Section>
          ))}
          <ItemsAndPrice order={order} />
          <Money order={order} />
          <Section title={text.orders.laundry}>
            <PlaceCard place={order.branch} />
          </Section>
          <Photos photos={order.photos} />
          <History order={order} />
        </>
      )}
    </QueryState>
  );
}
