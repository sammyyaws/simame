import type { Metadata } from "next";

import { RequireUser } from "@/components/layout/require-user";
import { text } from "@/content";
import { CustomerOrders } from "@/features/orders/customer-orders";

export const metadata: Metadata = { title: text.orders.title };

export default function Page() {
  return (
    <RequireUser>
      <CustomerOrders />
    </RequireUser>
  );
}
