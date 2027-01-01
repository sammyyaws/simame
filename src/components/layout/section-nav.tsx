"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { cx } from "@/lib/cx";

export type NavItem = {
  href: string;
  label: string;
  /** Match only this exact page. */ exact?: boolean;
  /** Things waiting there. */ count?: number;
};

export function SectionNav({ label, items }: { label: string; items: NavItem[] }) {
  const pathname = usePathname();
  return (
    <nav aria-label={label} className="mb-8 overflow-x-auto border-b border-line">
      <ul className="flex gap-6">
        {items.map(({ href, label, exact, count }) => {
          const isCurrent = pathname === href || (!exact && pathname.startsWith(`${href}/`));
          return (
            <li key={href}>
              <Link
                href={href}
                aria-current={isCurrent ? "page" : undefined}
                className={cx(
                  "flex min-h-11 items-center border-b-3 font-semibold whitespace-nowrap",
                  isCurrent
                    ? "border-primary text-ink"
                    : "border-transparent text-ink-muted hover:text-ink",
                )}
              >
                {label}
                {Boolean(count) && (
                  <span className="ml-2 rounded-full bg-peg px-2 text-sm text-on-peg">{count}</span>
                )}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
