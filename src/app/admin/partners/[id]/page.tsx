import type { Metadata } from "next";

import { text } from "@/content";
import { PartnerReview } from "@/features/admin/partner-review";

export const metadata: Metadata = { title: text.admin.partnersTitle };

export default function Page() {
  return <PartnerReview />;
}
