"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

import { PageHeader } from "@/components/ui/page";
import { Loading, QueryState } from "@/components/ui/query-state";
import { signInTo } from "@/config/routes";
import { text } from "@/content";
import { hasRole, useSession } from "@/features/auth/api";
import type { Role } from "@/lib/types";

/**
 * Sends visitors to sign in and explains when a role is missing.
 * This is for guidance only: the API decides what each person may see or change.
 */
export function RequireUser({ roles, children }: { roles?: Role[]; children: ReactNode }) {
  const session = useSession();
  const router = useRouter();
  const pathname = usePathname();
  const isSignedOut = session.data?.user === null;

  useEffect(() => {
    if (isSignedOut) router.replace(signInTo(pathname));
  }, [isSignedOut, pathname, router]);

  return (
    <QueryState query={session}>
      {({ user }) => {
        if (!user) return <Loading />;
        if (roles && !hasRole(user, roles))
          return <PageHeader title={text.errors.noAccessTitle} intro={text.errors.noAccess} />;
        return children;
      }}
    </QueryState>
  );
}
