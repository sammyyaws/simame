"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField, TextField } from "@/components/forms/fields";
import { Alert } from "@/components/ui/alert";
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

import { useNetworks, useSavePaymentAccount } from "./api";
import { useOwnPartner } from "./partner-area";

const copy = text.earnings;

const useEarnings = (page: number) =>
  useQuery({
    queryKey: ["partner", "earnings", page],
    queryFn: () => api<Earnings>(`${endpoints.partnerEarnings}?page=${page}`),
    placeholderData: keepPreviousData,
  });

function PaymentAccount() {
  const { payout_network, payout_number, payout_name } = useOwnPartner();
  const save = useSavePaymentAccount();
  const saved = useSaved();
  return (
    <div className="max-w-md">
      <QueryState query={useNetworks()}>
        {(networks) => (
          <AppForm
            initialValues={{
              network: networks.find(({ name }) => name === payout_network)?.code ?? "",
              number: payout_number,
              name: payout_name,
            }}
            schema={object({ network: requiredText, number: requiredText, name: requiredText })}
            submitLabel={text.common.save}
            onSubmit={(values) => save.mutateAsync(values).then(() => saved(copy.accountSaved))}
          >
            <SelectField
              name="network"
              label={copy.network}
              options={networks.map(({ code, name }) => ({ value: code, label: name }))}
            />
            <TextField name="number" label={copy.number} inputMode="numeric" autoComplete="off" />
            <TextField name="name" label={copy.accountName} />
          </AppForm>
        )}
      </QueryState>
    </div>
  );
}

export function PartnerEarnings() {
  const { payout_number } = useOwnPartner();
  const [page, setPage] = useState(1);
  return (
    <>
      <PageHeader title={copy.title} intro={copy.direct} />
      {!payout_number && (
        <div className="mb-8">
          <Alert tone="warning">{copy.noAccount}</Alert>
        </div>
      )}
      <QueryState query={useEarnings(page)}>
        {(data) => (
          <>
            {data.balances.map(({ currency, payable, held, owes }) => (
              <div key={currency} className="mb-8 space-y-2">
                {owes > 0 && (
                  <Alert tone="warning">
                    {fill(copy.owes, { amount: formatMoney(owes, currency) })}
                  </Alert>
                )}
                {payable > 0 && (
                  <p>
                    {copy.payable}: <strong>{formatMoney(payable, currency)}</strong>
                  </p>
                )}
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
            {data.payouts.length > 0 && (
              <Section title={copy.payouts}>
                <dl className="max-w-xl">
                  {data.payouts.map((payout) => (
                    <ValueRow
                      key={payout.id}
                      label={`${formatDate(payout.created_at)}, ${copy.payoutStatuses[payout.status]}`}
                      value={formatMoney(payout.amount, payout.currency)}
                    />
                  ))}
                </dl>
              </Section>
            )}
          </>
        )}
      </QueryState>
      <Section title={copy.accountTitle} intro={copy.accountHelp}>
        <PaymentAccount />
      </Section>
    </>
  );
}
