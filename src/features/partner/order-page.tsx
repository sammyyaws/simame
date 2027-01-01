"use client";

import { useParams, useRouter } from "next/navigation";
import { FieldArray } from "formik";
import { LuPlus, LuTrash2 } from "react-icons/lu";
import { array, lazy, object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField, TextAreaField, TextField } from "@/components/forms/fields";
import { ReasonForm } from "@/components/forms/reason-form";
import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Disclosure } from "@/components/ui/disclosure";
import { PageHeader, Section } from "@/components/ui/page";
import { PhotoButton } from "@/components/ui/photo-button";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { useCatalogue } from "@/features/catalogue/api";
import { useAddPhoto, useOrder, useOrderAction } from "@/features/orders/api";
import { ClaimConversation } from "@/features/orders/claims";
import {
  ItemsAndPrice,
  PhoneLink,
  Photos,
  PhotoStrip,
  Tracking,
} from "@/features/orders/order-parts";
import { OrderBadge } from "@/features/orders/status";
import { fill, formatDate, formatDay, mapLink } from "@/lib/format";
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

type ReceiveValues = {
  counts: Record<string, string>;
  extras: { item: string; quantity: string }[];
  note: string;
};

const receiveSchema = lazy(({ counts }: ReceiveValues) =>
  object({
    counts: object(Object.fromEntries(Object.keys(counts).map((id) => [id, wholeNumber(0)]))),
    extras: array().of(object({ item: requiredText, quantity: wholeNumber(1) })),
  }),
);

/** Priced items that are not on the order. Each value joins the service and the garment. */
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
      value: `${service} ${garment_type}`,
      label: [
        catalogue?.garment_types.find(({ id }) => id === garment_type)?.name,
        catalogue?.services.find(({ id }) => id === service)?.name,
      ].join(", "),
    }));
}

function Receive({ order }: Props) {
  const act = useAct(order);
  const options = useExtraOptions(order);
  return (
    <div className="max-w-xl">
      <p className="mb-5 text-ink-muted">{copy.receiveHelp}</p>
      <AppForm<ReceiveValues>
        initialValues={{
          counts: Object.fromEntries(order.items.map(({ id }) => [id, ""])),
          extras: [],
          note: "",
        }}
        schema={receiveSchema}
        submitLabel={copy.receive}
        onSubmit={({ counts, extras, note }) =>
          act(
            "receive",
            {
              note,
              counts: Object.entries(counts).map(([item, count]) => ({
                item,
                quantity: Number(count),
              })),
              extras: extras.map(({ item, quantity }) => {
                const [service, garment_type] = item.split(" ");
                return { service, garment_type, quantity: Number(quantity) };
              }),
            },
            copy.received,
          )
        }
      >
        {({ extras }) => (
          <>
            {order.items.map((item) => (
              <TextField
                key={item.id}
                name={`counts.${item.id}`}
                label={fill(copy.countOf, {
                  item: `${item.garment_name}, ${item.service_name}`,
                  count: item.quantity,
                })}
                inputMode="numeric"
                className="max-w-sm"
              />
            ))}
            <FieldArray name="extras">
              {({ push, remove }) => (
                <div className="space-y-4">
                  {extras.length > 0 && <h3 className="text-lg">{copy.extraTitle}</h3>}
                  {extras.map((_, index) => (
                    <div key={index} className="grid grid-cols-[1fr_6rem_auto] items-start gap-3">
                      <SelectField
                        name={`extras.${index}.item`}
                        label={copy.extraItem}
                        options={options}
                      />
                      <TextField
                        name={`extras.${index}.quantity`}
                        label={copy.extraCount}
                        inputMode="numeric"
                      />
                      <Button
                        variant="outline"
                        className="mt-7"
                        aria-label={text.common.remove}
                        onClick={() => remove(index)}
                      >
                        <LuTrash2 aria-hidden />
                      </Button>
                    </div>
                  ))}
                  {options.length > 0 && (
                    <Button variant="outline" onClick={() => push({ item: "", quantity: "" })}>
                      <LuPlus aria-hidden />
                      {copy.addExtra}
                    </Button>
                  )}
                </div>
              )}
            </FieldArray>
            <StagePhotos order={order} stage="received" />
            <TextAreaField name="note" label={copy.note} optional />
          </>
        )}
      </AppForm>
    </div>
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
          <Receive order={order} />
        ) : (
          !inbound.next_action && <Alert>{inbound.failure_reason || copy.waitingRider}</Alert>
        )}
        <Refuse order={order} />
      </div>
    );
  }
  if (order.status === "awaiting_approval") return <Alert>{copy.waitingAnswer}</Alert>;
  if (order.status === "at_laundry" || order.status === "processing")
    return (
      <div className="space-y-4">
        {order.status === "at_laundry" ? (
          <ActionButton run={() => act("start", {}, copy.started)}>{copy.start}</ActionButton>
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
          <AppForm
            initialValues={{ code: "" }}
            schema={object({ code: requiredText })}
            submitLabel={copy.collect}
            onSubmit={({ code }) => act("collect", { code: code.trim() }, copy.collected)}
          >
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
