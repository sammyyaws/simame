import type { ReactNode } from "react";

import { cx } from "@/lib/cx";

export function PageHeader({
  title,
  intro,
  aside,
}: {
  title: string;
  intro?: ReactNode;
  aside?: ReactNode;
}) {
  return (
    <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 className="text-3xl break-words">{title}</h1>
        {intro && <p className="mt-2 max-w-prose text-ink-muted">{intro}</p>}
      </div>
      {aside}
    </div>
  );
}

export function Section({
  title,
  intro,
  children,
  className,
}: {
  title: string;
  intro?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={cx("border-t border-line py-8 first:border-t-0 first:pt-0", className)}>
      <h2 className="text-xl">{title}</h2>
      {intro && <p className="mt-1 max-w-prose text-ink-muted">{intro}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

/** A bordered list whose rows share one outline, rather than a stack of cards. */
export function RowList({ children }: { children: ReactNode }) {
  return (
    <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface">
      {children}
    </ul>
  );
}
