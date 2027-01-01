import type { Metadata } from "next";

import { text } from "@/content";
import { Documents } from "@/features/partner/documents";

export const metadata: Metadata = { title: text.documents.title };

export default function Page() {
  return <Documents />;
}
