import Link from "next/link";
import type { ReactNode } from "react";
import { LuChevronRight } from "react-icons/lu";

/** One row of a RowList that opens another page. */
export const LinkRow = ({ href, children }: { href: string; children: ReactNode }) => (
  <li>
    <Link href={href} className="flex items-center gap-4 p-4 hover:bg-surface-muted">
      <div className="min-w-0 flex-1">{children}</div>
      <LuChevronRight aria-hidden className="shrink-0 text-xl text-ink-muted" />
    </Link>
  </li>
);

/** A label with an amount or other value at the end of the line. */
export const ValueRow = ({
  label,
  value,
  isStrong,
}: {
  label: ReactNode;
  value: ReactNode;
  isStrong?: boolean;
}) => (
  <div
    className={`flex justify-between gap-4 py-1 ${isStrong ? "mt-1 border-t border-line pt-2 text-lg font-semibold" : ""}`}
  >
    <dt>{label}</dt>
    <dd className="text-right tabular-nums">{value}</dd>
  </div>
);
