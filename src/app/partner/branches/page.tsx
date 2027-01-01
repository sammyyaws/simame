import type { Metadata } from "next";

import { text } from "@/content";
import { BranchList } from "@/features/partner/branch-list";

export const metadata: Metadata = { title: text.branches.title };

export default function Page() {
  return <BranchList />;
}
