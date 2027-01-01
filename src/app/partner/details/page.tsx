import type { Metadata } from "next";

import { text } from "@/content";
import { Details } from "@/features/partner/details";

export const metadata: Metadata = { title: text.partner.nav.details };

export default function Page() {
  return <Details />;
}
