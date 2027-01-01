import type { Metadata } from "next";

import { text } from "@/content";
import { AdminOrderPage } from "@/features/admin/orders";

export const metadata: Metadata = { title: text.adminOrders.title };

export default function Page() {
  return <AdminOrderPage />;
}
