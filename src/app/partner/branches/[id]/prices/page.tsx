import type { Metadata } from "next";

import { text } from "@/content";
import { PricesForm } from "@/features/partner/prices-form";

export const metadata: Metadata = { title: text.branches.nav.prices };

export default function Page() {
  return <PricesForm />;
}
