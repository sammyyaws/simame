import type { Metadata } from "next";

import { text } from "@/content";
import { NewBranch } from "@/features/partner/branch-pages";

export const metadata: Metadata = { title: text.branches.newTitle };

export default function Page() {
  return <NewBranch />;
}
