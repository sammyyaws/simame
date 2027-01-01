import type { Metadata } from "next";

import { text } from "@/content";
import { NewRider } from "@/features/admin/riders";

export const metadata: Metadata = { title: text.riders.add };

export default function Page() {
  return <NewRider />;
}
