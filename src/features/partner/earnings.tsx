"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { PayoutFields } from "@/components/forms/payout-fields";
import { ValueRow } from "@/components/ui/line-row";
import { Pager } from "@/components/ui/pager";
import { PageHeader, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { text } from "@/content";
import { api } from "@/lib/api";
import { fill, formatDate } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { Earnings } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText } from "@/lib/validation";

import { useUpdatePartner } from "./api";
import { useOwnPartner } from "./partner-area";

const copy = text.earnings;

const useEarnings = (page: number) =>
  useQuery({
    queryKey: ["partner", "earnings", page],
    queryFn: () => api<Earnings>(`${endpoints.partnerEarnings}?page=${page}`),
    placeholderData: keepPreviousData,
  });

function PayoutAccount() {
  const { payout_network, payout_number, payout_name } = useOwnPartner();
  const update = useUpdatePartner();
  const saved = useSaved();
  return (
    <div className="max-w-md">
      <AppForm
        initialValues={{ payout_network, payout_number, payout_name }}
        schema={object({
          payout_network: requiredText,
          payout_number: requiredText,
          payout_name: requiredText,
        })}
        submitLabel={text.common.save}
        onSubmit={(values) => update.mutateAsync(values).then(() => saved())}
      >
        <PayoutFields />
      </AppForm>
    </div>
  );
}

export function PartnerEarnings() {
  const [page, setPage] = useState(1);
  return (
    <>
      <PageHeader title={copy.title} />
      <QueryState query={useEarnings(page)}>
        {(data) => (
          <>
            {data.balances.map(({ currency, payable, held }) => (
              <div key={currency} className="mb-8">
                <p>{copy.payable}</p>
                <p className="font-display text-4xl font-bold">{formatMoney(payable, currency)}</p>
                {held > 0 && (
                  <p className="text-ink-muted">
                    {copy.held}: {formatMoney(held, currency)}
                  </p>
                )}
              </div>
            ))}
            {!data.balances.length && <p className="mb-8 text-ink-muted">{copy.none}</p>}
            {data.results.length > 0 && (
              <Section title={copy.history}>
                <dl className="max-w-xl">
                  {data.results.map((line) => (
                    <ValueRow
                      key={line.id}
                      label={
                        <>
                          {fill(copy.kinds[line.kind], { code: line.order_code ?? "" })}
                          <span className="block text-sm text-ink-muted">
                            {formatDate(line.created_at)}
                          </span>
                        </>
                      }
                      value={formatMoney(line.amount, line.currency)}
                    />
                  ))}
                </dl>
                <Pager data={data} page={page} onChange={setPage} />
              </Section>
            )}
            <Section title={copy.payouts}>
              {data.payouts.length ? (
                <dl className="max-w-xl">
                  {data.payouts.map((payout) => (
                    <ValueRow
                      key={payout.id}
                      label={`${formatDate(payout.created_at)}, ${copy.payoutStatuses[payout.status]}`}
                      value={formatMoney(payout.amount, payout.currency)}
                    />
                  ))}
                </dl>
              ) : (
                <p className="text-ink-muted">{copy.noPayouts}</p>
              )}
            </Section>
          </>
        )}
      </QueryState>
      <Section title={copy.accountTitle}>
        <PayoutAccount />
      </Section>
    </>
  );
}
