import type { Metadata } from "next";

import { text } from "@/content";
import { PartnerEarnings } from "@/features/partner/earnings";

export const metadata: Metadata = { title: text.earnings.title };

export default function Page() {
  return <PartnerEarnings />;
}
