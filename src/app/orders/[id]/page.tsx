import type { Metadata } from "next";

import { RequireUser } from "@/components/layout/require-user";
import { text } from "@/content";
import { CustomerOrderPage } from "@/features/orders/customer-order";

export const metadata: Metadata = { title: text.orders.title };

export default function Page() {
  return (
    <RequireUser>
      <CustomerOrderPage />
    </RequireUser>
  );
}
