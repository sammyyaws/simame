import type { Metadata } from "next";

import { text } from "@/content";
import { CatalogueEditor } from "@/features/admin/catalogue-editor";

export const metadata: Metadata = { title: text.catalogue.title };

export default function Page() {
  return <CatalogueEditor />;
}
