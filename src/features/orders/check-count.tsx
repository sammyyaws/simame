"use client";

import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextField } from "@/components/forms/fields";
import { ReasonForm } from "@/components/forms/reason-form";
import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { Disclosure } from "@/components/ui/disclosure";
import { text } from "@/content";
import { fill, formatDate } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { CustomerOrder } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { wholeNumber } from "@/lib/validation";

import { useOrderAction, usePay } from "./api";
import { PhotoStrip } from "./order-parts";

const copy = text.orders;
type Props = { order: CustomerOrder };

const inboundOf = (order: CustomerOrder) =>
  order.handovers.find(({ direction }) => direction === "inbound");

/** What was ordered next to what was counted, with the lines that differ marked. */
function Comparison({ order }: Props) {
  return (
    <table className="w-full max-w-xl rounded-lg bg-surface text-left text-ink">
      <thead>
        <tr className="border-b border-line">
          <th className="p-3">{copy.itemsTitle}</th>
          <th className="p-3 text-right">{copy.youEntered}</th>
          <th className="p-3 text-right">{copy.counted}</th>
        </tr>
      </thead>
      <tbody>
        {order.items.map((item) => {
          const isDifferent = item.counted_quantity !== item.quantity;
          return (
            <tr
              key={item.id}
              className={isDifferent ? "bg-warning-soft font-semibold text-warning" : undefined}
            >
              <td className="p-3">
                {item.garment_name}, {item.service_name}
              </td>
              <td className="p-3 text-right tabular-nums">{item.quantity}</td>
              <td className="p-3 text-right tabular-nums">{item.counted_quantity}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function ChooseItems({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const saved = useSaved();
  return (
    <Disclosure label={copy.choose}>
      <p className="mb-4">{copy.chooseHelp}</p>
      <AppForm
        initialValues={{
          items: Object.fromEntries(
            order.items.map(({ id, billed_quantity }) => [id, String(billed_quantity)]),
          ),
        }}
        schema={object({
          items: object(Object.fromEntries(order.items.map(({ id }) => [id, wholeNumber(0)]))),
        })}
        submitLabel={copy.chooseSave}
        onSubmit={async ({ items }) => {
          const body = {
            items: Object.entries(items).map(([item, quantity]) => ({
              item,
              quantity: Number(quantity),
            })),
          };
          await act.mutateAsync({ action: "choose", body });
          saved(copy.chosen);
        }}
      >
        {order.items.map((item) => (
          <TextField
            key={item.id}
            name={`items.${item.id}`}
            label={`${item.garment_name}, ${item.service_name}`}
            inputMode="numeric"
            className="max-w-60"
          />
        ))}
      </AppForm>
    </Disclosure>
  );
}

function Recount({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const saved = useSaved();
  if (order.is_count_final) return null;
  return (
    <Disclosure label={copy.recount}>
      <p className="mb-4">{copy.recountHelp}</p>
      <ReasonForm
        label={copy.recountReason}
        submitLabel={copy.recountSend}
        onSubmit={async (reason) => {
          await act.mutateAsync({ action: "recount", body: { reason } });
          saved(copy.recountSent);
        }}
      />
    </Disclosure>
  );
}

function TakeBack({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const back = order.handovers.find(({ direction }) => direction === "return");
  const take = (by_self: boolean) => () =>
    act.mutateAsync({ action: "take-back", body: { by_self } });
  return (
    <Disclosure label={copy.takeBack}>
      <p className="mb-4">{copy.takeBackHelp}</p>
      <div className="flex flex-wrap gap-3">
        <ActionButton variant="danger" run={take(true)} done={copy.takenBack}>
          {copy.takeBackSelf}
        </ActionButton>
        {back?.method !== "self_service" && (
          <ActionButton variant="danger" run={take(false)} done={copy.takenBack}>
            {copy.takeBackRider}
          </ActionButton>
        )}
      </div>
    </Disclosure>
  );
}

/** The customer agrees with the count by paying, or says what should happen instead. */
export function CheckCount({ order }: Props) {
  const pay = usePay();
  const sum = (key: "quantity" | "counted_quantity") =>
    order.items.reduce((total, item) => total + (item[key] ?? 0), 0);
  const numbers = { entered: sum("quantity"), counted: sum("counted_quantity") };
  const isSame = order.items.every((item) => item.counted_quantity === item.quantity);
  const inbound = inboundOf(order);
  const note = order.counts.at(-1)?.note;
  const amount = formatMoney(order.amount_due, order.currency);
  const payButton = (label: string) => (
    <ActionButton run={() => pay.mutateAsync(order.id)}>{fill(label, { amount })}</ActionButton>
  );

  if (order.is_unwashed)
    return (
      <Alert tone="warning">
        <p className="mb-3">{fill(copy.takeBackPay, { amount })}</p>
        {payButton(copy.pay)}
      </Alert>
    );
  const question = order.is_count_final
    ? copy.countDecided
    : isSame
      ? copy.countSame
      : copy.countDifferent;
  return (
    <Alert tone={isSame ? "neutral" : "warning"}>
      <h2 className="text-xl">{copy.countTitle}</h2>
      <p className="mt-2 mb-4 text-lg">{fill(question, numbers)}</p>
      <Comparison order={order} />
      {inbound?.item_count && (
        <p className="mt-3">{fill(copy.countRider, { count: inbound.item_count })}</p>
      )}
      {note && <p className="mt-3">{fill(copy.countNote, { note })}</p>}
      <div className="my-4">
        <PhotoStrip isLarge photos={order.photos.filter(({ stage }) => stage === "received")} />
      </div>
      {payButton(copy.countPay)}
      {order.answer_by && (
        <p className="my-3">
          {fill(copy.countAnswerBy, { time: formatDate(order.answer_by, order.branch.timezone) })}
        </p>
      )}
      <Recount order={order} />
      <ChooseItems key={order.total} order={order} />
      <TakeBack order={order} />
    </Alert>
  );
}

/** At the door: agree with the rider's count before they leave. */
export function ConfirmPickup({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const inbound = inboundOf(order);
  if (inbound?.status !== "in_transit" || !inbound.item_count || inbound.count_confirmed_at)
    return null;
  return (
    <Alert tone="warning">
      <h2 className="text-lg">{fill(copy.pickupTitle, { count: inbound.item_count })}</h2>
      <p className="my-2">{copy.pickupHelp}</p>
      <ActionButton
        run={() => act.mutateAsync({ action: "confirm-pickup" })}
        done={copy.pickupSaved}
      >
        {copy.pickupYes}
      </ActionButton>
    </Alert>
  );
}
