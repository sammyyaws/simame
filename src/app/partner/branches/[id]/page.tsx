import type { Metadata } from "next";

import { text } from "@/content";
import { EditBranch } from "@/features/partner/branch-pages";

export const metadata: Metadata = { title: text.branches.nav.label };

export default function Page() {
  return <EditBranch />;
}
