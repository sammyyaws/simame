import type { Metadata } from "next";

import { text } from "@/content";
import { PartnerList } from "@/features/admin/partner-list";

export const metadata: Metadata = { title: text.admin.partnersTitle };

export default function Page() {
  return <PartnerList />;
}
