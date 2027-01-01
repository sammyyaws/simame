import type { Metadata } from "next";

import { text } from "@/content";
import { AdminMoney } from "@/features/admin/money";

export const metadata: Metadata = { title: text.adminMoney.title };

export default function Page() {
  return <AdminMoney />;
}
