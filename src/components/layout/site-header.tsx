"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef } from "react";
import { LuMenu } from "react-icons/lu";

import { ThemeToggle } from "@/components/ui/theme-toggle";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { ADMIN_ROLES, hasRole, useSession, useSignOut } from "@/features/auth/api";
import { useAppDispatch } from "@/store";
import { notify } from "@/store/notices";

import { Logo } from "./logo";

const item = "flex min-h-11 items-center font-semibold hover:underline underline-offset-4";

function Links() {
  const { data } = useSession();
  const signOut = useSignOut();
  const router = useRouter();
  const dispatch = useAppDispatch();
  const user = data?.user;

  const leave = () =>
    signOut.mutate(undefined, {
      onSuccess: () => {
        router.push(routes.home);
        dispatch(notify(text.auth.signedOut));
      },
    });

  return (
    <>
      <Link className={item} href={routes.laundries}>
        {text.nav.findLaundry}
      </Link>
      {user && (
        <Link className={item} href={routes.orders}>
          {text.nav.orders}
        </Link>
      )}
      <Link className={item} href={routes.partner}>
        {user ? text.nav.partner : text.nav.forLaundries}
      </Link>
      {hasRole(user, ADMIN_ROLES) && (
        <Link className={item} href={routes.admin}>
          {text.nav.admin}
        </Link>
      )}
      {user ? (
        <>
          <Link className={item} href={routes.account}>
            {text.nav.account}
          </Link>
          <button type="button" className={item} onClick={leave} disabled={signOut.isPending}>
            {text.nav.signOut}
          </button>
        </>
      ) : (
        <Link className={item} href={routes.signIn}>
          {text.nav.signIn}
        </Link>
      )}
    </>
  );
}

export function SiteHeader() {
  const menu = useRef<HTMLDetailsElement>(null);
  const pathname = usePathname();

  useEffect(() => {
    if (menu.current) menu.current.open = false;
  }, [pathname]);

  return (
    <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
      <Logo />
      <div className="flex items-center gap-2 sm:gap-6">
        <nav aria-label={text.nav.main} className="hidden gap-6 lg:flex">
          <Links />
        </nav>
        <ThemeToggle />
        <details ref={menu} className="relative lg:hidden">
          <summary
            aria-label={text.nav.menu}
            className="grid size-11 list-none place-items-center rounded-lg text-xl hover:bg-surface-muted [&::-webkit-details-marker]:hidden"
          >
            <LuMenu aria-hidden />
          </summary>
          <nav
            aria-label={text.nav.main}
            className="absolute right-0 z-40 mt-2 w-52 rounded-lg border border-line-strong bg-surface px-4 py-2"
          >
            <Links />
          </nav>
        </details>
      </div>
    </header>
  );
}
