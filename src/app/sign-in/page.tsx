import type { Metadata } from "next";
import { Suspense } from "react";

import { Loading } from "@/components/ui/query-state";
import { text } from "@/content";
import { SignInForm } from "@/features/auth/sign-in-form";

export const metadata: Metadata = { title: text.nav.signIn };

export default function Page() {
  return (
    <div className="max-w-md">
      <Suspense fallback={<Loading />}>
        <SignInForm />
      </Suspense>
    </div>
  );
}
