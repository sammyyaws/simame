"use client";

import { useParams, useRouter } from "next/navigation";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextAreaField, TextField } from "@/components/forms/fields";
import { ReasonForm } from "@/components/forms/reason-form";
import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { Disclosure } from "@/components/ui/disclosure";
import { ValueRow } from "@/components/ui/line-row";
import { PageHeader, Section } from "@/components/ui/page";
import { PhotoButton } from "@/components/ui/photo-button";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { useCatalogue } from "@/features/catalogue/api";
import { useAddPhoto, useOrder, useOrderAction } from "@/features/orders/api";
import { ClaimConversation } from "@/features/orders/claims";
import { CountForm, extraValue } from "@/features/orders/count-form";
import {
  ItemsAndPrice,
  PhoneLink,
  Photos,
  PhotoStrip,
  Tracking,
} from "@/features/orders/order-parts";
import { OrderBadge } from "@/features/orders/status";
import { fill, formatDate, formatDay, mapLink } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { Handover, PartnerOrder, PhotoStage, RiderAction } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText, wholeNumber } from "@/lib/validation";

import { usePrices } from "./api";

const copy = text.partnerOrders;
type Props = { order: PartnerOrder };

const useAct = (order: PartnerOrder) => {
  const action = useOrderAction("partner", order.id);
  const saved = useSaved();
  return async (name: string, body: object, done: string) => {
    await action.mutateAsync({ action: name, body });
    saved(done);
  };
};

/** Photos for one step, with a button to add more. */
function StagePhotos({ order, stage }: Props & { stage: PhotoStage }) {
  const add = useAddPhoto("partner", order.id);
  return (
    <div className="space-y-3">
      <PhotoStrip photos={order.photos.filter((photo) => photo.stage === stage)} />
      <PhotoButton onSend={(file) => add.mutateAsync({ file, stage })} />
    </div>
  );
}

// --- Counting

/** Priced items that are not on the order. */
function useExtraOptions(order: PartnerOrder) {
  const prices = usePrices(order.branch.id).data?.prices ?? [];
  const catalogue = useCatalogue().data;
  return prices
    .filter(
      (price) =>
        !order.items.some(
          (item) => item.service === price.service && item.garment_type === price.garment_type,
        ),
    )
    .map(({ service, garment_type }) => ({
      value: extraValue(service, garment_type),
      label: [
        catalogue?.garment_types.find(({ id }) => id === garment_type)?.name,
        catalogue?.services.find(({ id }) => id === service)?.name,
      ].join(", "),
    }));
}

function Count({
  order,
  help,
  label,
  isPrefilled,
}: Props & { help: string; label: string; isPrefilled?: boolean }) {
  const act = useAct(order);
  const inbound = order.handovers.find(({ direction }) => direction === "inbound");
  return (
    <div className="max-w-xl">
      <p className="mb-5 text-ink-muted">{help}</p>
      {inbound?.item_count && (
        <p className="mb-5 font-semibold">{fill(copy.riderCount, { count: inbound.item_count })}</p>
      )}
      <CountForm
        key={order.counts.length}
        order={order}
        submitLabel={label}
        extraOptions={useExtraOptions(order)}
        isPrefilled={isPrefilled}
        onSubmit={(body) => act("count", body, copy.received)}
      >
        <StagePhotos order={order} stage="received" />
      </CountForm>
    </div>
  );
}

const CorrectCount = ({ order }: Props) =>
  order.is_count_final ? null : (
    <Disclosure label={copy.correct}>
      <Count order={order} help={copy.correctHelp} label={copy.correct} isPrefilled />
    </Disclosure>
  );

/** Shown when the customer pays for fewer items than were counted. */
function WashOnly({ order }: Props) {
  const partly = order.items.filter((item) => item.billed_quantity < (item.counted_quantity ?? 0));
  if (!partly.length) return null;
  return (
    <Alert tone="warning">
      <p className="font-semibold">{copy.washOnlyTitle}</p>
      <ul>
        {partly.map((item) => (
          <li key={item.id}>
            {fill(copy.washOnly, {
              item: `${item.garment_name}, ${item.service_name}`,
              billed: item.billed_quantity,
              rest: (item.counted_quantity ?? 0) - item.billed_quantity,
            })}
          </li>
        ))}
      </ul>
    </Alert>
  );
}

// --- The laundry's own rider

const tripPhotos: Record<string, PhotoStage> = {
  "inbound collect": "collected_from_customer",
  "return collect": "collected_from_laundry",
  "return hand_over": "delivered",
};

function OwnTrip({ order, handover }: Props & { handover: Handover }) {
  const act = useAct(order);
  const action = handover.next_action;
  if (!action) return null;
  const { direction } = handover;
  const stage = tripPhotos[`${direction} ${action}`];
  const send = (name: RiderAction, body = {}) =>
    act("trip", { direction, action: name, ...body }, copy.tripSaved);
  // Once the rider has the clothes on the way in, they can only arrive.
  const canFail =
    handover.status === "on_the_way" ||
    (handover.status === "in_transit" && direction === "return");
  return (
    <div className="max-w-xl space-y-4">
      <h3 className="text-lg">{copy.tripTitle}</h3>
      <div>
        <p>{handover.address}</p>
        <p className="text-ink-muted">{handover.landmark}</p>
        <p className="mt-2 flex flex-wrap gap-x-6 gap-y-2">
          <a
            href={mapLink(handover.latitude ?? "", handover.longitude ?? "")}
            target="_blank"
            rel="noreferrer"
            className="font-semibold text-primary underline underline-offset-4"
          >
            {text.common.checkMap}
          </a>
          <PhoneLink phone={handover.phone} />
        </p>
      </div>
      {stage && <StagePhotos order={order} stage={stage} />}
      {action === "collect" ? (
        <AppForm
          initialValues={{ item_count: "" }}
          schema={object({ item_count: wholeNumber(1) })}
          submitLabel={copy.tripActions.collect}
          onSubmit={({ item_count }) => send("collect", { item_count: Number(item_count) })}
        >
          <TextField
            name="item_count"
            label={text.trip.itemCount}
            inputMode="numeric"
            className="max-w-60"
          />
        </AppForm>
      ) : (
        <ActionButton run={() => send(action)}>{copy.tripActions[action]}</ActionButton>
      )}
      {canFail && (
        <Disclosure label={copy.tripActions.fail}>
          <ReasonForm
            label={text.trip.failReason}
            submitLabel={copy.tripActions.fail}
            onSubmit={(reason) => send("fail", { reason })}
          />
        </Disclosure>
      )}
    </div>
  );
}

// --- What to do next

function NewReadyDate({ order }: Props) {
  const act = useAct(order);
  return (
    <Disclosure label={copy.newDate}>
      <div className="max-w-md">
        <AppForm
          initialValues={{ expected_ready_at: "", reason: "" }}
          schema={object({ expected_ready_at: requiredText, reason: requiredText })}
          submitLabel={copy.newDate}
          onSubmit={({ expected_ready_at, reason }) =>
            act(
              "ready-date",
              { expected_ready_at: new Date(expected_ready_at).toISOString(), reason },
              copy.dateChanged,
            )
          }
        >
          <TextField name="expected_ready_at" type="datetime-local" label={copy.newDateTime} />
          <TextAreaField name="reason" label={copy.newDateReason} />
        </AppForm>
      </div>
    </Disclosure>
  );
}

function Refuse({ order }: Props) {
  const action = useOrderAction("partner", order.id);
  const router = useRouter();
  const saved = useSaved();
  if (!order.refuse_until || order.handovers[0]?.status !== "scheduled") return null;
  return (
    <Disclosure label={copy.refuse}>
      <div className="max-w-xl">
        <p className="mb-4">
          {fill(copy.refuseHelp, { time: formatDate(order.refuse_until, order.branch.timezone) })}
        </p>
        <ReasonForm
          label={copy.refuseReason}
          submitLabel={copy.refuse}
          onSubmit={async (reason) => {
            await action.mutateAsync({ action: "refuse", body: { reason } });
            saved(copy.refused);
            router.push(routes.partnerOrders);
          }}
        />
      </div>
    </Disclosure>
  );
}

function NextStep({ order }: Props) {
  const act = useAct(order);
  const inbound = order.handovers.find(({ direction }) => direction === "inbound");
  const back = order.handovers.find(({ direction }) => direction === "return");
  if (!inbound || !back) return null;

  if (order.status === "confirmed") {
    const isHere = inbound.method === "self_service" || inbound.status === "in_transit";
    return (
      <div className="space-y-6">
        {inbound.next_action && <OwnTrip order={order} handover={inbound} />}
        {isHere ? (
          <Count order={order} help={copy.receiveHelp} label={copy.receive} />
        ) : (
          !inbound.next_action && <Alert>{inbound.failure_reason || copy.waitingRider}</Alert>
        )}
        <Refuse order={order} />
      </div>
    );
  }
  if (order.status === "awaiting_approval")
    return (
      <div className="space-y-4">
        <Alert>{copy.waitingAnswer}</Alert>
        {!order.is_unwashed && <CorrectCount order={order} />}
      </div>
    );
  if (order.status === "recount")
    return (
      <div className="space-y-6">
        <Alert tone="warning">
          <h2 className="text-lg">{copy.recountTitle}</h2>
        </Alert>
        <Count order={order} help={copy.recountHelp} label={copy.receive} />
      </div>
    );
  if (order.status === "disputed") return <Alert>{copy.disputed}</Alert>;
  if (order.status === "at_laundry" || order.status === "processing")
    return (
      <div className="space-y-4">
        <WashOnly order={order} />
        {order.status === "at_laundry" ? (
          <>
            <ActionButton run={() => act("start", {}, copy.started)}>{copy.start}</ActionButton>
            <CorrectCount order={order} />
          </>
        ) : (
          <ActionButton run={() => act("ready", {}, copy.markedReady)}>{copy.ready}</ActionButton>
        )}
        <NewReadyDate order={order} />
      </div>
    );
  if (order.status === "ready" && !order.finished_at) {
    if (back.next_action) return <OwnTrip order={order} handover={back} />;
    if (back.method === "self_service")
      return (
        <div className="max-w-sm">
          <h2 className="mb-4 text-xl">{copy.collectTitle}</h2>
          {order.is_unwashed && <p className="mb-4 font-semibold">{copy.unwashed}</p>}
          <AppForm
            initialValues={{ code: "", item_count: "" }}
            schema={object({ code: requiredText, item_count: wholeNumber(1) })}
            submitLabel={copy.collect}
            onSubmit={({ code, item_count }) =>
              act("collect", { code: code.trim(), item_count: Number(item_count) }, copy.collected)
            }
          >
            <TextField name="item_count" label={copy.returnCount} inputMode="numeric" />
            <TextField
              name="code"
              label={copy.collectCode}
              inputMode="numeric"
              autoComplete="off"
            />
          </AppForm>
        </div>
      );
    return <Alert>{back.failure_reason || copy.waitingSimame}</Alert>;
  }
  return null;
}

export function PartnerOrderPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <QueryState query={useOrder("partner", id)}>
      {(order) => (
        <>
          <PageHeader
            title={fill(text.orders.order, { code: order.code })}
            intro={`${order.branch.name}. ${fill(copy.day, { date: formatDay(order.scheduled_date) })}.`}
            aside={<OrderBadge status={order.status} />}
          />
          <div className="mb-10 empty:hidden">
            <NextStep order={order} />
          </div>
          <dl className="mb-8 max-w-xl">
            <ValueRow
              isStrong
              label={order.received_at ? copy.share : copy.shareEstimate}
              value={formatMoney(order.your_share, order.currency)}
            />
          </dl>
          <Section title={copy.customer}>
            <p>{order.customer_name || copy.noName}</p>
            <PhoneLink phone={order.customer_phone} />
          </Section>
          {order.claims.map((claim) => (
            <ClaimConversation key={claim.id} claim={claim} currency={order.currency} />
          ))}
          <ItemsAndPrice order={order} />
          <Tracking order={order} />
          <Photos photos={order.photos} />
        </>
      )}
    </QueryState>
  );
}
