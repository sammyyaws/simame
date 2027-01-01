import type { Metadata } from "next";

import { text } from "@/content";
import { AdminClaimPage } from "@/features/admin/claims";

export const metadata: Metadata = { title: text.adminClaims.title };

export default function Page() {
  return <AdminClaimPage />;
}
