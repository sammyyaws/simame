import type { Metadata } from "next";

import { RequireUser } from "@/components/layout/require-user";
import { text } from "@/content";
import { AccountForm } from "@/features/auth/account-form";

export const metadata: Metadata = { title: text.account.title };

export default function Page() {
  return (
    <RequireUser>
      <AccountForm />
    </RequireUser>
  );
}
