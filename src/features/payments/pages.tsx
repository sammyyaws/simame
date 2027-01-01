"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect } from "react";

import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { Button, ButtonLink } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { api } from "@/lib/api";
import type { Payment } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";

const copy = text.payment;

const Missing = () => (
  <>
    <Alert tone="warning">{copy.missing}</Alert>
    <ButtonLink href={routes.orders} className="mt-4">
      {text.orders.title}
    </ButtonLink>
  </>
);

/** Where the payment company sends people back. The API decides whether the money arrived. */
export function PaymentReturn() {
  const reference = useSearchParams().get("reference");
  return reference ? <Check reference={reference} /> : <Missing />;
}

function Check({ reference }: { reference: string }) {
  const router = useRouter();
  const saved = useSaved();
  const query = useQuery({
    queryKey: ["payment", reference],
    queryFn: () => api<Payment>(endpoints.paymentCheck(reference), { method: "POST" }),
    staleTime: 0,
  });
  const payment = query.data;
  const isPaid = Boolean(payment && payment.status !== "pending" && payment.status !== "failed");

  useEffect(() => {
    if (!isPaid || !payment) return;
    saved(copy.paid);
    router.replace(routes.order(payment.order));
    // Runs once, when the payment turns out to be paid.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isPaid]);

  return (
    <QueryState query={query}>
      {({ order }) =>
        isPaid ? (
          <PageHeader title={copy.paid} />
        ) : (
          <>
            <PageHeader title={copy.notPaid} intro={copy.notPaidHelp} />
            <div className="flex flex-wrap gap-3">
              <Button busy={query.isFetching} onClick={() => query.refetch()}>
                {copy.checkAgain}
              </Button>
              <ButtonLink variant="outline" href={routes.order(order)}>
                {copy.toOrder}
              </ButtonLink>
            </div>
          </>
        )
      }
    </QueryState>
  );
}

/** The pretend checkout page. The API refuses it when a real payment company is set. */
export function SandboxCheckout() {
  const reference = useSearchParams().get("reference");
  const router = useRouter();
  const finish = useMutation({
    mutationFn: (is_paid: boolean) =>
      api<void>(endpoints.paymentSandbox, { method: "POST", body: { reference, is_paid } }),
  });
  if (!reference) return <Missing />;
  const choose = (isPaid: boolean) => async () => {
    await finish.mutateAsync(isPaid);
    router.push(`/pay/return?reference=${encodeURIComponent(reference)}`);
  };
  return (
    <>
      <PageHeader title={copy.sandboxTitle} intro={copy.sandboxHelp} />
      <div className="flex flex-wrap gap-3">
        <ActionButton run={choose(true)}>{copy.sandboxPay}</ActionButton>
        <ActionButton variant="danger" run={choose(false)}>
          {copy.sandboxFail}
        </ActionButton>
      </div>
    </>
  );
}
