import type { Metadata } from "next";

import { text } from "@/content";
import { PartnerOrders } from "@/features/partner/orders";

export const metadata: Metadata = { title: text.partnerOrders.title };

export default function Page() {
  return <PartnerOrders />;
}
