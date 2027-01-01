"use client";

import Link from "next/link";
import { LuChevronRight, LuCircle, LuCircleCheck } from "react-icons/lu";

import { Alert, Badge } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { PageHeader, RowList, Section } from "@/components/ui/page";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { errorMessage } from "@/lib/errors";
import type { PartnerStep } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";

import { useBranches, useSubmitPartner } from "./api";
import { useOwnPartner } from "./partner-area";
import { statusTone } from "./status";

const copy = text.partner;
const STEPS: PartnerStep[] = ["documents", "branches", "schedule", "prices", "payment_account"];

export function Overview() {
  const partner = useOwnPartner();
  const branches = useBranches().data ?? [];
  const submit = useSubmitPartner();
  const saved = useSaved();

  // Take the owner to the branch that still needs work.
  const active = branches.filter((branch) => branch.is_active);
  const needsSchedule = active.find((b) => !b.schedule.hours.length || !b.schedule.daily_capacity);
  const needsPrices = active.find((branch) => !branch.price_count);
  const links: Record<PartnerStep, string> = {
    documents: routes.partnerDocuments,
    payment_account: routes.partnerEarnings,
    branches: active.length ? routes.partnerBranches : routes.partnerNewBranch,
    schedule: needsSchedule ? routes.partnerSchedule(needsSchedule.id) : routes.partnerBranches,
    prices: needsPrices ? routes.partnerPrices(needsPrices.id) : routes.partnerBranches,
  };

  return (
    <>
      <PageHeader
        title={partner.name}
        intro={copy.statusHelp[partner.status]}
        aside={<Badge tone={statusTone[partner.status]}>{copy.status[partner.status]}</Badge>}
      />
      {partner.status_reason && (
        <div className="mb-8 whitespace-pre-line">
          <Alert tone={statusTone[partner.status]}>{partner.status_reason}</Alert>
        </div>
      )}
      {partner.is_editable && (
        <Section title={copy.stepsTitle}>
          <RowList>
            {STEPS.map((step) => {
              const isDone = !partner.missing_steps.includes(step);
              const Icon = isDone ? LuCircleCheck : LuCircle;
              return (
                <li key={step}>
                  <Link
                    href={links[step]}
                    className="flex items-center gap-4 p-4 hover:bg-surface-muted"
                  >
                    <Icon
                      aria-label={isDone ? copy.stepDone : copy.stepTodo}
                      className={isDone ? "text-2xl text-success" : "text-2xl text-line-strong"}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block font-semibold">{copy.steps[step].title}</span>
                      <span className="text-ink-muted">{copy.steps[step].body}</span>
                    </span>
                    <LuChevronRight aria-hidden className="text-xl text-ink-muted" />
                  </Link>
                </li>
              );
            })}
          </RowList>
          <div className="mt-6 space-y-4">
            {submit.isError && <Alert tone="danger">{errorMessage(submit.error)}</Alert>}
            <Button
              disabled={partner.missing_steps.length > 0}
              busy={submit.isPending}
              onClick={() => submit.mutate(undefined, { onSuccess: () => saved(copy.submitted) })}
            >
              {copy.submit}
            </Button>
          </div>
        </Section>
      )}
    </>
  );
}
