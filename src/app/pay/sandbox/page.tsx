import type { Metadata } from "next";
import { Suspense } from "react";

import { RequireUser } from "@/components/layout/require-user";
import { Loading } from "@/components/ui/query-state";
import { text } from "@/content";
import { SandboxCheckout } from "@/features/payments/pages";

export const metadata: Metadata = { title: text.payment.sandboxTitle };

export default function Page() {
  return (
    <RequireUser>
      <Suspense fallback={<Loading />}>
        <SandboxCheckout />
      </Suspense>
    </RequireUser>
  );
}
