import type { Metadata } from "next";

import { text } from "@/content";
import { PartnerOrderPage } from "@/features/partner/order-page";

export const metadata: Metadata = { title: text.partnerOrders.title };

export default function Page() {
  return <PartnerOrderPage />;
}
