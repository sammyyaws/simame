"use client";

import { useParams } from "next/navigation";
import { number, object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextAreaField } from "@/components/forms/fields";
import { StarsField } from "@/components/forms/stars-field";
import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { ButtonLink } from "@/components/ui/button";
import { Disclosure } from "@/components/ui/disclosure";
import { PageHeader, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { fill, formatDate } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { CustomerOrder, Direction, Handover } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";

import { useCollectionCode, useOrder, useOrderAction, usePay } from "./api";
import { ClaimConversation, ReportProblem } from "./claims";
import { ItemsAndPrice, Photos, PlaceCard, Tracking } from "./order-parts";
import { OrderBadge } from "./status";

const copy = text.orders;

type Props = { order: CustomerOrder };

const handoverOf = (order: CustomerOrder, direction: Direction) =>
  order.handovers.find((handover) => handover.direction === direction);

function PayButton({ order }: Props) {
  const pay = usePay();
  return (
    <ActionButton run={() => pay.mutateAsync(order.id)}>
      {fill(copy.pay, { amount: formatMoney(order.amount_due, order.currency) })}
    </ActionButton>
  );
}

const PayNow = ({ order, message }: Props & { message: string }) => (
  <Alert tone="warning">
    <p className="mb-3">{message}</p>
    <PayButton order={order} />
  </Alert>
);

function Refused({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const time = order.answer_by ? formatDate(order.answer_by, order.branch.timezone) : "";
  return (
    <Alert tone="warning">
      <h2 className="text-lg">{fill(copy.refusedTitle, { laundry: order.branch.name })}</h2>
      <p className="my-2">{order.status_reason}</p>
      <p className="mb-4">{fill(copy.refusedHelp, { time })}</p>
      <div className="flex flex-wrap gap-3">
        <ButtonLink href={`${routes.laundries}?order=${order.id}`}>{copy.chooseOther}</ButtonLink>
        <ActionButton
          variant="outline"
          run={() => act.mutateAsync({ action: "cancel" })}
          done={copy.cancelled}
        >
          {copy.refund}
        </ActionButton>
      </div>
    </Alert>
  );
}

function PriceChange({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const change = order.adjustments[0];
  const time = order.answer_by ? formatDate(order.answer_by, order.branch.timezone) : "";
  if (order.amount_due > 0)
    return <PayNow order={order} message={fill(copy.adjustPay, { time })} />;
  if (!change) return null;
  const answer = (is_accepted: boolean) => () =>
    act.mutateAsync({ action: "adjustment", body: { is_accepted } });
  return (
    <Alert tone="warning">
      <h2 className="text-lg">{copy.adjustTitle}</h2>
      {change.note && <p className="my-2">{change.note}</p>}
      <p className="my-3 max-w-prose">
        {fill(copy.adjustHelp, { amount: formatMoney(change.new_total, order.currency), time })}
      </p>
      <div className="flex flex-wrap gap-3">
        <ActionButton run={answer(true)}>{copy.accept}</ActionButton>
        <ActionButton variant="outline" run={answer(false)}>
          {copy.refuse}
        </ActionButton>
      </div>
    </Alert>
  );
}

function FailedTrip({ order, handover }: Props & { handover: Handover }) {
  const act = useOrderAction("customer", order.id);
  const { direction } = handover;
  const amount = formatMoney(handover.fee, order.currency);
  const retry = (by_self: boolean) => () =>
    act.mutateAsync({ action: "retry", body: { direction, by_self } });
  return (
    <Alert tone="warning">
      <h2 className="text-lg">{copy.failedTitle}</h2>
      <p className="my-2">{handover.failure_reason}</p>
      {handover.retry_pay_by ? (
        <p className="mb-3">
          {fill(copy.retryPay, { amount: formatMoney(order.amount_due, order.currency) })}
        </p>
      ) : null}
      <div className="flex flex-wrap gap-3">
        {handover.retry_pay_by ? (
          <PayButton order={order} />
        ) : (
          <ActionButton run={retry(false)}>
            {handover.fee ? fill(copy.retryRider, { amount }) : copy.retryRiderFree}
          </ActionButton>
        )}
        <ActionButton variant="outline" run={retry(true)}>
          {direction === "inbound" ? copy.retrySelfInbound : copy.retrySelfReturn}
        </ActionButton>
      </div>
    </Alert>
  );
}

const BigCode = ({ children }: { children: string }) => (
  <p className="font-display text-4xl font-bold tracking-widest">{children}</p>
);

function CollectionCode({ order }: Props) {
  const make = useCollectionCode(order.id);
  return (
    <Alert tone="success">
      <h2 className="text-lg">{copy.codeTitle}</h2>
      <p className="my-2">{copy.codeHelp}</p>
      {make.data && <BigCode>{make.data.code}</BigCode>}
      <ActionButton variant="outline" run={() => make.mutateAsync()} className="mt-2">
        {copy.getCode}
      </ActionButton>
    </Alert>
  );
}

function Finish({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  return (
    <Alert tone="success">
      <h2 className="text-lg">{copy.finishTitle}</h2>
      <p className="my-2">{copy.finishHelp}</p>
      <ActionButton run={() => act.mutateAsync({ action: "complete" })} done={copy.finished}>
        {copy.finish}
      </ActionButton>
    </Alert>
  );
}

/** The one thing the customer should do now, if there is one. */
function NextStep({ order }: Props) {
  const inbound = handoverOf(order, "inbound");
  const back = handoverOf(order, "return");
  const failed = order.handovers.find((handover) => handover.status === "failed");
  const hasOpenClaim = order.claims.some(
    (claim) => claim.answer_by || claim.status === "under_review",
  );

  if (order.status === "awaiting_payment")
    return (
      <PayNow
        order={order}
        message={fill(copy.payBy, {
          time: order.answer_by ? formatDate(order.answer_by, order.branch.timezone) : "",
        })}
      />
    );
  if (order.status === "choosing_laundry") return <Refused order={order} />;
  if (order.status === "awaiting_approval") return <PriceChange order={order} />;
  if (order.status === "cancelled")
    return order.status_reason ? <Alert>{order.status_reason}</Alert> : null;
  if (failed) return <FailedTrip order={order} handover={failed} />;
  if (order.status === "confirmed" && inbound?.method === "self_service")
    return (
      <Alert>
        <p>{copy.dropOffHelp}</p>
        <BigCode>{order.code}</BigCode>
      </Alert>
    );
  if (order.status === "ready") {
    if (order.finished_at) return hasOpenClaim ? null : <Finish order={order} />;
    if (back?.method === "self_service") return <CollectionCode order={order} />;
  }
  return null;
}

function ReviewSection({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const saved = useSaved();
  if (order.review)
    return (
      <Section title={text.review.yours}>
        <p className="font-semibold">{fill(text.review.star, { count: order.review.rating })}</p>
        <p>{order.review.comment}</p>
      </Section>
    );
  if (order.status !== "completed") return null;
  return (
    <Section title={text.review.title}>
      <div className="max-w-xl">
        <AppForm
          initialValues={{ rating: 0, comment: "" }}
          schema={object({ rating: number().min(1, text.validation.required) })}
          submitLabel={text.review.send}
          onSubmit={async (body) => {
            await act.mutateAsync({ action: "review", body });
            saved(text.review.sent);
          }}
        >
          <StarsField name="rating" label={text.review.rating} />
          <TextAreaField
            name="comment"
            label={text.review.comment}
            hint={text.review.commentHint}
            optional
          />
        </AppForm>
      </div>
    </Section>
  );
}

function Cancel({ order }: Props) {
  const act = useOrderAction("customer", order.id);
  const inbound = handoverOf(order, "inbound");
  const hasLeft = inbound?.status === "in_transit" || inbound?.status === "done";
  const isOpen = order.status === "awaiting_payment" || order.status === "confirmed";
  if (!isOpen || hasLeft) return null;
  return (
    <Disclosure label={copy.cancel}>
      <p className="mb-3 max-w-prose">{copy.cancelHelp}</p>
      <ActionButton
        variant="danger"
        run={() => act.mutateAsync({ action: "cancel" })}
        done={copy.cancelled}
      >
        {copy.cancel}
      </ActionButton>
    </Disclosure>
  );
}

export function CustomerOrderPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <QueryState query={useOrder("customer", id)}>
      {(order) => {
        const isOver = order.status === "completed" || order.status === "cancelled";
        return (
          <>
            <PageHeader
              title={fill(copy.order, { code: order.code })}
              intro={order.branch.name}
              aside={<OrderBadge status={order.status} />}
            />
            <div className="mb-10 empty:hidden">
              <NextStep order={order} />
            </div>
            {order.confirmed_at && <Tracking order={order} />}
            {order.claims.map((claim) => (
              <ClaimConversation
                key={claim.id}
                claim={claim}
                currency={order.currency}
                canWithdraw
              />
            ))}
            <ReviewSection order={order} />
            <ItemsAndPrice order={order} />
            <Section title={copy.laundry}>
              <PlaceCard place={order.branch} />
            </Section>
            <Photos photos={order.photos} />
            <div className="border-t border-line pt-6">
              {isOver && (
                <ButtonLink
                  variant="outline"
                  href={`${routes.laundry(order.branch.id)}?again=${order.id}`}
                >
                  {copy.again}
                </ButtonLink>
              )}
              {order.can_report && <ReportProblem order={order} />}
              <Cancel order={order} />
            </div>
          </>
        );
      }}
    </QueryState>
  );
}
