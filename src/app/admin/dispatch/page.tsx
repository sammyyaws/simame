import type { Metadata } from "next";

import { text } from "@/content";
import { Dispatch } from "@/features/admin/dispatch";

export const metadata: Metadata = { title: text.dispatch.title };

export default function Page() {
  return <Dispatch />;
}
