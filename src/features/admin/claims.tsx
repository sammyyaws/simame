"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { lazy, object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { MoneyField, SelectField, TextAreaField } from "@/components/forms/fields";
import { ButtonLink } from "@/components/ui/button";
import { Choices } from "@/components/ui/choices";
import { LinkRow } from "@/components/ui/line-row";
import { Pager } from "@/components/ui/pager";
import { PageHeader, RowList, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { ClaimThread, isDecided } from "@/features/orders/claims";
import { fill } from "@/lib/format";
import { formatMoney, fromInput } from "@/lib/money";
import type { AdminClaim, ClaimStatus } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { money, requiredText } from "@/lib/validation";

import { useAdminChange, useAdminClaim, useAdminClaims } from "./operations-api";

const copy = text.adminClaims;
const filters: Record<keyof typeof copy.filters, ClaimStatus[]> = {
  open: ["open", "under_review", "waiting_customer", "waiting_laundry"],
  decided: ["upheld", "rejected", "closed"],
};
type Filter = keyof typeof filters;

export function AdminClaims() {
  const [{ filter, page }, setView] = useState<{ filter: Filter; page: number }>({
    filter: "open",
    page: 1,
  });
  return (
    <>
      <PageHeader title={copy.title} />
      <div className="mb-6">
        <Choices
          label={text.partnerOrders.filter}
          value={filter}
          onChange={(next) => setView({ filter: next, page: 1 })}
          options={(Object.keys(filters) as Filter[]).map((value) => ({
            value,
            label: copy.filters[value],
          }))}
        />
      </div>
      <QueryState query={useAdminClaims(filters[filter], page)}>
        {(data) =>
          data.results.length ? (
            <>
              <RowList>
                {data.results.map((claim) => (
                  <LinkRow key={claim.id} href={routes.adminClaim(claim.id)}>
                    <p className="font-semibold">{text.claims.kinds[claim.kind]}</p>
                    <p>{fill(copy.line, { laundry: claim.branch_name, code: claim.order_code })}</p>
                    <p className="text-ink-muted">{text.claims.statuses[claim.status]}</p>
                  </LinkRow>
                ))}
              </RowList>
              <Pager data={data} page={page} onChange={(next) => setView({ filter, page: next })} />
            </>
          ) : (
            <p className="text-ink-muted">{copy.empty}</p>
          )
        }
      </QueryState>
    </>
  );
}

function Ask({ claim }: { claim: AdminClaim }) {
  const change = useAdminChange();
  const saved = useSaved();
  return (
    <AppForm
      key={claim.messages.length}
      initialValues={{ side: "", body: "" }}
      schema={object({ side: requiredText, body: requiredText })}
      submitLabel={copy.ask}
      onSubmit={async (body) => {
        await change.mutateAsync({ path: `${endpoints.adminClaims}${claim.id}/ask/`, body });
        saved(copy.asked);
      }}
    >
      <SelectField
        name="side"
        label={copy.askSide}
        options={[
          { value: "customer", label: copy.askCustomer },
          { value: "laundry", label: copy.askLaundry },
        ]}
      />
      <TextAreaField name="body" label={copy.question} />
    </AppForm>
  );
}

const UPHOLD = "uphold";
type DecisionValues = {
  decision: string;
  responsible: string;
  compensation: string;
  reason: string;
};

function Decide({ claim }: { claim: AdminClaim }) {
  const change = useAdminChange();
  const saved = useSaved();
  const { currency } = claim;
  const payers = (["laundry", "rider", "simame"] as const).filter(
    (side) => side !== "rider" || claim.can_recover_from_rider,
  );
  return (
    <AppForm<DecisionValues>
      initialValues={{ decision: "", responsible: "", compensation: "", reason: "" }}
      schema={lazy(({ decision }: DecisionValues) =>
        object({
          decision: requiredText,
          reason: requiredText,
          ...(decision === UPHOLD && { responsible: requiredText, compensation: money(currency) }),
        }),
      )}
      submitLabel={copy.decide}
      onSubmit={async ({ decision, responsible, compensation, reason }) => {
        const isUpheld = decision === UPHOLD;
        await change.mutateAsync({
          path: `${endpoints.adminClaims}${claim.id}/decision/`,
          body: {
            is_upheld: isUpheld,
            reason,
            responsible: isUpheld ? responsible : "",
            compensation: isUpheld ? fromInput(compensation, currency) : 0,
          },
        });
        saved(copy.decided);
      }}
    >
      {({ decision }) => (
        <>
          <SelectField
            name="decision"
            label={copy.isUpheld}
            options={[
              { value: UPHOLD, label: copy.uphold },
              { value: "reject", label: copy.reject },
            ]}
          />
          {decision === UPHOLD && (
            <>
              <SelectField
                name="responsible"
                label={copy.responsible}
                options={payers.map((value) => ({
                  value,
                  label: copy.responsibleOptions[value],
                }))}
              />
              <MoneyField
                name="compensation"
                label={copy.compensation}
                currency={currency}
                hint={fill(copy.limit, { amount: formatMoney(claim.compensation_limit, currency) })}
              />
            </>
          )}
          <TextAreaField name="reason" label={copy.reason} />
        </>
      )}
    </AppForm>
  );
}

export function AdminClaimPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <QueryState query={useAdminClaim(id)}>
      {(claim) => (
        <>
          <PageHeader
            title={text.claims.kinds[claim.kind]}
            intro={fill(copy.line, { laundry: claim.branch_name, code: claim.order_code })}
            aside={
              <ButtonLink variant="outline" href={routes.adminOrder(claim.order)}>
                {text.payment.toOrder}
              </ButtonLink>
            }
          />
          <ClaimThread claim={claim} currency={claim.currency} />
          {claim.rider_name && (
            <p className="mt-4">{fill(copy.rider, { name: claim.rider_name })}</p>
          )}
          {!isDecided(claim) && (
            <div className="mt-8 grid gap-x-12 lg:grid-cols-2">
              <Section title={copy.askTitle}>
                <Ask claim={claim} />
              </Section>
              <Section title={copy.decideTitle} className="lg:border-t-0 lg:pt-0">
                <Decide claim={claim} />
              </Section>
            </div>
          )}
        </>
      )}
    </QueryState>
  );
}
