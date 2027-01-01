import type { Metadata } from "next";

import { text } from "@/content";
import { Overview } from "@/features/partner/overview";

export const metadata: Metadata = { title: text.partner.nav.label };

export default function Page() {
  return <Overview />;
}
