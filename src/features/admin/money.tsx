"use client";

import Link from "next/link";
import { useState } from "react";
import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextField } from "@/components/forms/fields";
import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { ValueRow } from "@/components/ui/line-row";
import { Pager } from "@/components/ui/pager";
import { PageHeader, RowList, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { fill } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { LedgerAccount, Payout } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText } from "@/lib/validation";

import { useAdminChange, useFailedRefunds, useFinance, usePayouts } from "./operations-api";

const copy = text.adminMoney;
// In the ledger these are positive when Simame has or spends money; the rest are owed or earned.
const DEBITS: LedgerAccount[] = ["cash", "payment_fees"];
const accounts = Object.keys(copy.accounts) as LedgerAccount[];

function Report() {
  const [period, setPeriod] = useState({ start: "", end: "" });
  const input = (name: keyof typeof period, label: string) => (
    <label className="font-semibold">
      <span className="mb-1 block">{label}</span>
      <input
        type="date"
        value={period[name]}
        onChange={({ target }) => setPeriod({ ...period, [name]: target.value })}
        className="min-h-11 rounded-lg border border-line-strong bg-surface px-3 font-normal"
      />
    </label>
  );
  return (
    <Section title={copy.report}>
      <div className="mb-6 flex flex-wrap gap-4">
        {input("start", copy.from)}
        {input("end", copy.until)}
      </div>
      <QueryState query={useFinance(period)}>
        {(reports) =>
          reports.length ? (
            reports.map((report) => (
              <div key={report.currency} className="mb-6 max-w-xl">
                <dl className="mb-4">
                  {accounts.map((account) => (
                    <ValueRow
                      key={account}
                      label={copy.accounts[account]}
                      value={formatMoney(
                        // Adding zero avoids showing "-0.00".
                        report.accounts[account] * (DEBITS.includes(account) ? 1 : -1) + 0,
                        report.currency,
                      )}
                    />
                  ))}
                </dl>
                <Alert tone={report.is_balanced ? "success" : "danger"}>
                  {report.is_balanced ? copy.balanced : copy.notBalanced}
                </Alert>
              </div>
            ))
          ) : (
            <p className="text-ink-muted">{copy.empty}</p>
          )
        }
      </QueryState>
    </Section>
  );
}

function PayoutRow({ payout }: { payout: Payout }) {
  const change = useAdminChange();
  const saved = useSaved();
  const path = `${endpoints.adminPayouts}${payout.id}/`;
  return (
    <li className="grid gap-4 p-4 md:grid-cols-[1fr_20rem]">
      <div>
        <p className="font-semibold">
          {payout.payee_name}: {formatMoney(payout.amount, payout.currency)}
        </p>
        <p className="text-ink-muted">
          {payout.payout_number
            ? `${payout.payout_network}, ${payout.payout_number}, ${payout.payout_name}`
            : copy.noAccount}
        </p>
        <ActionButton
          variant="plain"
          run={() => change.mutateAsync({ path: `${path}cancel/` })}
          done={copy.cancelled}
        >
          {copy.cancel}
        </ActionButton>
      </div>
      <AppForm
        initialValues={{ transfer_reference: "" }}
        schema={object({ transfer_reference: requiredText })}
        submitLabel={copy.markPaid}
        className="space-y-3"
        onSubmit={async (body) => {
          await change.mutateAsync({ path: `${path}paid/`, body });
          saved(copy.paid);
        }}
      >
        <TextField name="transfer_reference" label={copy.transferReference} autoComplete="off" />
      </AppForm>
    </li>
  );
}

function Payouts() {
  const [page, setPage] = useState(1);
  const change = useAdminChange<{ created: number }>();
  const saved = useSaved();
  return (
    <Section title={copy.payouts}>
      <ActionButton
        variant="outline"
        className="mb-6"
        run={async () => {
          const { created } = await change.mutateAsync({
            path: `${endpoints.adminPayouts}prepare/`,
          });
          saved(fill(copy.prepared, { count: created }));
        }}
      >
        {copy.prepare}
      </ActionButton>
      <QueryState query={usePayouts(page)}>
        {(data) =>
          data.results.length ? (
            <>
              <RowList>
                {data.results.map((payout) => (
                  <PayoutRow key={payout.id} payout={payout} />
                ))}
              </RowList>
              <Pager data={data} page={page} onChange={setPage} />
            </>
          ) : (
            <p className="text-ink-muted">{copy.noPayouts}</p>
          )
        }
      </QueryState>
    </Section>
  );
}

function Refunds() {
  const [page, setPage] = useState(1);
  const change = useAdminChange();
  return (
    <Section title={copy.refunds}>
      <QueryState query={useFailedRefunds(page)}>
        {(data) =>
          data.results.length ? (
            <>
              <RowList>
                {data.results.map((refund) => (
                  <li
                    key={refund.id}
                    className="flex flex-wrap items-center justify-between gap-4 p-4"
                  >
                    <div>
                      <Link
                        href={routes.adminOrder(refund.order)}
                        className="font-semibold text-primary underline underline-offset-4"
                      >
                        {refund.order_code}
                      </Link>
                      <p>
                        {formatMoney(refund.amount, refund.currency)}, {refund.reason}
                      </p>
                      <p className="text-ink-muted">{refund.failure}</p>
                    </div>
                    <ActionButton
                      variant="outline"
                      run={() =>
                        change.mutateAsync({
                          path: `${endpoints.adminRefunds}${refund.id}/retry/`,
                        })
                      }
                      done={copy.retried}
                    >
                      {copy.retry}
                    </ActionButton>
                  </li>
                ))}
              </RowList>
              <Pager data={data} page={page} onChange={setPage} />
            </>
          ) : (
            <p className="text-ink-muted">{copy.noRefunds}</p>
          )
        }
      </QueryState>
    </Section>
  );
}

export const AdminMoney = () => (
  <>
    <PageHeader title={copy.title} />
    <Payouts />
    <Refunds />
    <Report />
  </>
);
