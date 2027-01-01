"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField, TextAreaField } from "@/components/forms/fields";
import { ActionButton } from "@/components/ui/action-button";
import { Badge } from "@/components/ui/alert";
import { Disclosure } from "@/components/ui/disclosure";
import { Section } from "@/components/ui/page";
import { PhotoButton } from "@/components/ui/photo-button";
import { endpoints } from "@/config/endpoints";
import { text } from "@/content";
import { api } from "@/lib/api";
import { fill, formatDate } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { Claim, ClaimKind, ClaimStatus, CustomerOrder } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText } from "@/lib/validation";

import { useAddPhoto, useOrderAction } from "./api";
import { PhotoStrip } from "./order-parts";

const copy = text.claims;
const DECIDED: ClaimStatus[] = ["upheld", "rejected", "closed"];
const kinds = Object.entries(copy.kinds).map(([value, label]) => ({ value, label }));

export const isDecided = (claim: Claim) => DECIDED.includes(claim.status);

function useClaimAction(claim: Claim) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ action, body = {} }: { action: string; body?: object }) =>
      api<Claim>(`${endpoints.claims}${claim.id}/${action}/`, { method: "POST", body }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["orders"] }),
  });
}

/** The report and the conversation about it, as everyone sees it. */
export function ClaimThread({ claim, currency }: { claim: Claim; currency: string }) {
  return (
    <div className="max-w-xl space-y-3">
      <p className="flex flex-wrap items-center gap-2 font-semibold">
        {copy.kinds[claim.kind]}
        <Badge tone={isDecided(claim) ? "neutral" : "warning"}>{copy.statuses[claim.status]}</Badge>
      </p>
      <p className="whitespace-pre-line">{claim.description}</p>
      {claim.messages.map((message) => (
        <div key={message.id} className="border-l-3 border-line pl-3">
          <p className="text-sm text-ink-muted">
            {copy.authors[message.author_role]}, {formatDate(message.created_at)}
          </p>
          <p className="whitespace-pre-line">{message.body}</p>
        </div>
      ))}
      {claim.decision_reason && <p className="whitespace-pre-line">{claim.decision_reason}</p>}
      {claim.compensation > 0 && (
        <p className="font-semibold">
          {fill(copy.compensation, { amount: formatMoney(claim.compensation, currency) })}
        </p>
      )}
      {claim.answer_by && (
        <p className="text-ink-muted">
          {fill(copy.answerBy, { time: formatDate(claim.answer_by) })}
        </p>
      )}
    </div>
  );
}

/** The thread with a box to answer, for the customer and the laundry. */
export function ClaimConversation({
  claim,
  currency,
  canWithdraw,
}: {
  claim: Claim;
  currency: string;
  canWithdraw?: boolean;
}) {
  const act = useClaimAction(claim);
  return (
    <Section title={copy.yourReport}>
      <ClaimThread claim={claim} currency={currency} />
      {!isDecided(claim) && (
        <div className="mt-6 max-w-xl">
          <AppForm
            key={claim.messages.length} // A sent message clears the box.
            initialValues={{ body: "" }}
            schema={object({ body: requiredText })}
            submitLabel={copy.sendMessage}
            onSubmit={(body) => act.mutateAsync({ action: "messages", body })}
          >
            <TextAreaField name="body" label={copy.message} />
          </AppForm>
          {canWithdraw && (
            <ActionButton variant="plain" run={() => act.mutateAsync({ action: "withdraw" })}>
              {copy.withdraw}
            </ActionButton>
          )}
        </div>
      )}
    </Section>
  );
}

export function ReportProblem({ order }: { order: CustomerOrder }) {
  const act = useOrderAction("customer", order.id);
  const addPhoto = useAddPhoto("customer", order.id);
  const saved = useSaved();
  return (
    <Disclosure label={copy.open}>
      <div className="max-w-xl">
        <h3 className="text-lg">{copy.title}</h3>
        <p className="mb-4 text-ink-muted">
          {fill(copy.limit, { amount: formatMoney(order.compensation_limit, order.currency) })}
        </p>
        <AppForm<{ kind: ClaimKind | ""; description: string }>
          initialValues={{ kind: "", description: "" }}
          schema={object({ kind: requiredText, description: requiredText })}
          submitLabel={copy.send}
          onSubmit={async (body) => {
            await act.mutateAsync({ action: "claims", body });
            saved(copy.sent);
          }}
        >
          <SelectField name="kind" label={copy.kind} options={kinds} />
          <TextAreaField name="description" label={copy.description} />
          <PhotoStrip photos={order.photos.filter((photo) => photo.stage === "claim")} />
          <PhotoButton onSend={(file) => addPhoto.mutateAsync({ file })} />
        </AppForm>
      </div>
    </Disclosure>
  );
}
