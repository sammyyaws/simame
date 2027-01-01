"use client";

import { Formik } from "formik";
import { useParams } from "next/navigation";

import { TextAreaField } from "@/components/forms/fields";
import { Alert, Badge } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { PageHeader, RowList, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { text } from "@/content";
import { useCatalogue } from "@/features/catalogue/api";
import { DocumentState } from "@/features/partner/documents";
import { statusTone } from "@/features/partner/status";
import { errorMessage } from "@/lib/errors";
import { fill, formatList, mapLink, weekdayName } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { AdminPartner, PartnerDecision } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";

import { useAdminPartner, useDecide } from "./api";

const copy = text.admin;
type Branch = AdminPartner["branches"][number];

function BranchDetails({ branch }: { branch: Branch }) {
  const catalogue = useCatalogue().data;
  const { hours, daily_capacity } = branch.schedule;
  return (
    <li className="space-y-3 p-4">
      <div>
        <p className="font-semibold">{branch.name}</p>
        <p className="text-ink-muted">
          {branch.address}, {branch.landmark}, {branch.city_name}. {branch.phone}
        </p>
        <a
          href={mapLink(branch.latitude, branch.longitude)}
          target="_blank"
          rel="noreferrer"
          className="font-semibold text-primary underline underline-offset-4"
        >
          {text.common.checkMap}
        </a>
      </div>
      <details>
        <summary className="min-h-11 content-center font-semibold">
          {text.branches.nav.schedule}
        </summary>
        <ul className="text-ink-muted">
          {hours.map((day) => (
            <li key={day.weekday}>
              {weekdayName(day.weekday)}: {day.opens_at.slice(0, 5)} {text.schedule.to}{" "}
              {day.closes_at.slice(0, 5)}
            </li>
          ))}
          {daily_capacity && <li>{fill(text.branches.perDay, { count: daily_capacity })}</li>}
        </ul>
      </details>
      <details>
        <summary className="min-h-11 content-center font-semibold">
          {fill(text.branches.priceCount, { count: branch.price_count })}
        </summary>
        {catalogue?.services.map((service) => {
          const prices = branch.prices.filter((price) => price.service === service.id);
          if (!prices.length) return null;
          return (
            <div key={service.id} className="mb-3">
              <p className="font-semibold">{service.name}</p>
              <ul className="text-ink-muted">
                {prices.map((price) => (
                  <li key={price.garment_type}>
                    {catalogue.garment_types.find(({ id }) => id === price.garment_type)?.name}:{" "}
                    {formatMoney(price.amount, price.currency)}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </details>
    </li>
  );
}

function DecisionForm({ partner }: { partner: AdminPartner }) {
  const decide = useDecide(partner.id);
  const saved = useSaved();
  const options = partner.available_decisions;
  if (!options.length) return null;
  const canGiveReason = options.some((option) => option.needs_reason);

  return (
    <Section title={copy.decisionTitle}>
      {/* Each button is its own decision, so this does not use the single-button AppForm. */}
      <Formik initialValues={{ reason: "" }} onSubmit={() => undefined}>
        {({ values, setErrors, setTouched }) => {
          const choose = (decision: PartnerDecision, needsReason: boolean) => {
            if (needsReason && !values.reason.trim()) {
              setTouched({ reason: true }, false);
              setErrors({ reason: text.validation.required });
              return;
            }
            const reason = needsReason ? values.reason.trim() : "";
            decide.mutate({ decision, reason }, { onSuccess: () => saved(copy.decided[decision]) });
          };
          return (
            <div className="max-w-xl space-y-4">
              {canGiveReason && <TextAreaField name="reason" label={copy.reason} />}
              {decide.isError && <Alert tone="danger">{errorMessage(decide.error)}</Alert>}
              <div className="flex flex-wrap gap-3">
                {options.map(({ decision, needs_reason }) => (
                  <Button
                    key={decision}
                    variant={needs_reason ? "danger" : "primary"}
                    busy={decide.isPending}
                    onClick={() => choose(decision, needs_reason)}
                  >
                    {copy.decisions[decision]}
                  </Button>
                ))}
              </div>
            </div>
          );
        }}
      </Formik>
    </Section>
  );
}

export function PartnerReview() {
  const { id } = useParams<{ id: string }>();
  return (
    <QueryState query={useAdminPartner(id)}>
      {(partner) => (
        <>
          <PageHeader
            title={partner.name}
            intro={[partner.phone, partner.email].filter(Boolean).join(", ")}
            aside={
              <Badge tone={statusTone[partner.status]}>{text.partner.status[partner.status]}</Badge>
            }
          />
          {partner.status_reason && (
            <div className="mb-8 whitespace-pre-line">
              <Alert tone={statusTone[partner.status]}>{partner.status_reason}</Alert>
            </div>
          )}
          {partner.missing_steps.length > 0 && (
            <div className="mb-8">
              <Alert tone="warning">
                {fill(copy.missing, {
                  steps: formatList(
                    partner.missing_steps.map((step) => text.partner.steps[step].title),
                  ),
                })}
              </Alert>
            </div>
          )}
          <Section title={copy.owner}>
            <p>{partner.owner_name || copy.noName}</p>
            <p className="text-ink-muted">{partner.owner_phone}</p>
          </Section>
          {partner.order_count > 0 && (
            <Section title={copy.countRecord}>
              <p>
                {fill(copy.questioned, {
                  questioned: partner.questioned_counts,
                  total: partner.order_count,
                })}
              </p>
            </Section>
          )}
          <Section title={copy.documents}>
            <RowList>
              {partner.documents.map((document) => (
                <li key={document.type} className="p-4">
                  <p className="font-semibold">{document.name}</p>
                  <DocumentState document={document} />
                </li>
              ))}
            </RowList>
          </Section>
          <Section title={copy.branches}>
            {partner.branches.length ? (
              <RowList>
                {partner.branches.map((branch) => (
                  <BranchDetails key={branch.id} branch={branch} />
                ))}
              </RowList>
            ) : (
              <p className="text-ink-muted">{copy.noBranches}</p>
            )}
          </Section>
          <DecisionForm key={partner.status} partner={partner} />
        </>
      )}
    </QueryState>
  );
}
