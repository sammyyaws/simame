import type { Metadata } from "next";

import { text } from "@/content";
import { RiderPage } from "@/features/admin/riders";

export const metadata: Metadata = { title: text.riders.title };

export default function Page() {
  return <RiderPage />;
}
