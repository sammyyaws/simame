"use client";

import { ValueRow } from "@/components/ui/line-row";
import { Section } from "@/components/ui/page";
import { text } from "@/content";
import { cx } from "@/lib/cx";
import { fill, formatDate, weekdayName } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { Order, OrderPhoto, PhotoStage, Place, Totals } from "@/lib/types";

import { WashingLine } from "./washing-line";

/** Pieces of an order page that customers, laundries and administrators share. */
const copy = text.orders;
const link = "text-primary font-semibold underline underline-offset-4";

export function Tracking({ order }: { order: Order }) {
  const { timezone } = order.branch;
  const { expected_ready_at: expected, promised_ready_at: promised } = order;
  const isWaiting = !order.ready_at && order.status !== "cancelled";
  const isLate = expected && promised && new Date(expected) > new Date(promised);
  return (
    <Section title={copy.tracking}>
      {isWaiting && expected && (
        <p className="mb-6">
          {fill(copy.expected, { date: formatDate(expected, timezone) })}
          {isLate && (
            <span className="block text-ink-muted">
              {fill(copy.late, { date: formatDate(promised, timezone) })}
            </span>
          )}
        </p>
      )}
      <WashingLine
        isSmall
        steps={order.timeline.map(({ code, at }) => ({
          label: copy.steps[code],
          detail: at ? formatDate(at, timezone) : undefined,
          isDone: Boolean(at),
        }))}
      />
    </Section>
  );
}

export const TotalRows = ({ totals, isEstimate }: { totals: Totals; isEstimate?: boolean }) => {
  const money = (amount: number) => formatMoney(amount, totals.currency);
  return (
    <>
      <ValueRow label={text.money.laundry} value={money(totals.items_total)} />
      {totals.express_charge > 0 && (
        <ValueRow label={text.money.express} value={money(totals.express_charge)} />
      )}
      {totals.delivery_total > 0 && (
        <ValueRow label={text.money.delivery} value={money(totals.delivery_total)} />
      )}
      <ValueRow
        isStrong
        label={isEstimate ? text.money.estimate : text.money.total}
        value={money(totals.total)}
      />
    </>
  );
};

export function ItemsAndPrice({ order }: { order: Order }) {
  const isChanged =
    order.received_at && order.original_total !== order.total && order.status !== "cancelled";
  return (
    <Section title={copy.itemsTitle} intro={order.is_unwashed ? copy.unwashed : undefined}>
      <dl className="max-w-xl">
        {order.items.map((item) => {
          const isDifferent =
            item.counted_quantity !== null && item.counted_quantity !== item.quantity;
          return (
            <ValueRow
              key={item.id}
              label={
                <>
                  {item.quantity ? `${item.quantity} × ` : ""}
                  {item.garment_name}, {item.service_name}
                  {isDifferent && (
                    <span className="block text-sm font-semibold text-warning">
                      {item.quantity ? "" : `${copy.extra}, `}
                      {fill(copy.countedLine, { count: item.counted_quantity ?? 0 })}
                    </span>
                  )}
                </>
              }
              value={formatMoney(item.billed_quantity * item.unit_amount, order.currency)}
            />
          );
        })}
        <div className="mt-2 border-t border-line pt-2">
          <TotalRows totals={order} isEstimate={!order.received_at} />
          {isChanged && (
            <div className="text-ink-muted">
              <ValueRow
                label={text.money.original}
                value={formatMoney(order.original_total, order.currency)}
              />
            </div>
          )}
        </div>
      </dl>
    </Section>
  );
}

export const OpeningHours = ({ hours }: Pick<Place, "hours">) => (
  <ul className="text-ink-muted">
    {hours.map((day) => (
      <li key={day.weekday}>
        {weekdayName(day.weekday)}: {day.opens_at} {text.schedule.to} {day.closes_at}
      </li>
    ))}
  </ul>
);

export const PhoneLink = ({ phone }: { phone: string }) => (
  <a href={`tel:${phone}`} className={link}>
    {fill(text.common.call, { phone })}
  </a>
);

/** Everything someone needs to find the shop. */
export function PlaceCard({ place }: { place: Place }) {
  return (
    <div className="flex flex-wrap gap-6">
      {place.photo && (
        // A photo served by the API; the image optimiser cannot reach it.
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={place.photo}
          alt={place.name}
          loading="lazy"
          className="aspect-4/3 w-full max-w-64 rounded-xl object-cover"
        />
      )}
      <div className="space-y-2">
        <p className="font-semibold">{place.name}</p>
        <p>
          {place.address}, {place.city}
          <span className="block text-ink-muted">{place.landmark}</span>
        </p>
        <p className="flex flex-wrap gap-x-6 gap-y-2">
          <a href={place.map_link} target="_blank" rel="noreferrer" className={link}>
            {copy.directions}
          </a>
          <PhoneLink phone={place.phone} />
        </p>
        <details>
          <summary className="min-h-11 content-center font-semibold">{copy.hours}</summary>
          <OpeningHours hours={place.hours} />
        </details>
      </div>
    </div>
  );
}

export const PhotoStrip = ({ photos, isLarge }: { photos: OrderPhoto[]; isLarge?: boolean }) => (
  <ul className="flex flex-wrap gap-3">
    {photos.map((photo) => (
      <li key={photo.id}>
        <a href={photo.url} target="_blank" rel="noreferrer">
          {/* Private links that expire, so they must not go through the image optimiser. */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={photo.url}
            alt={text.common.photo}
            loading="lazy"
            className={cx(
              "rounded-lg border border-line object-cover",
              isLarge ? "h-56 max-w-full" : "size-24",
            )}
          />
        </a>
      </li>
    ))}
  </ul>
);

export function Photos({ photos }: { photos: OrderPhoto[] }) {
  if (!photos.length) return null;
  const stages = [...new Set(photos.map((photo) => photo.stage))] as PhotoStage[];
  return (
    <Section title={copy.photos}>
      <div className="flex flex-wrap gap-8">
        {stages.map((stage) => (
          <div key={stage}>
            <p className="mb-2 text-ink-muted">{copy.photoStages[stage]}</p>
            <PhotoStrip photos={photos.filter((photo) => photo.stage === stage)} />
          </div>
        ))}
      </div>
    </Section>
  );
}
