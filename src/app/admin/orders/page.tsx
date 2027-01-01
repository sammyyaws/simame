import type { Metadata } from "next";
import { Suspense } from "react";

import { Loading } from "@/components/ui/query-state";
import { text } from "@/content";
import { AdminOrders } from "@/features/admin/orders";

export const metadata: Metadata = { title: text.adminOrders.title };

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <AdminOrders />
    </Suspense>
  );
}
