import type { Metadata } from "next";

import { text } from "@/content";
import { AdminSettings } from "@/features/admin/settings";

export const metadata: Metadata = { title: text.settings.title };

export default function Page() {
  return <AdminSettings />;
}
