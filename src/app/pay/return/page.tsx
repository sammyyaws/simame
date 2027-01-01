import type { Metadata } from "next";
import { Suspense } from "react";

import { RequireUser } from "@/components/layout/require-user";
import { Loading } from "@/components/ui/query-state";
import { text } from "@/content";
import { PaymentReturn } from "@/features/payments/pages";

export const metadata: Metadata = { title: text.payment.checking };

export default function Page() {
  return (
    <RequireUser>
      <Suspense fallback={<Loading />}>
        <PaymentReturn />
      </Suspense>
    </RequireUser>
  );
}
