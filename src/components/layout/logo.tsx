import Link from "next/link";

import { routes } from "@/config/routes";
import { text } from "@/content";

/** The name pegged to a line. */
export const Logo = () => (
  <Link
    href={routes.home}
    aria-label={text.nav.home}
    className="relative flex h-11 items-end border-t-2 border-ink px-1 font-display text-2xl font-bold"
  >
    <span aria-hidden className="absolute -top-1.5 left-3 h-3.5 w-1.5 rounded-xs bg-peg" />
    <span aria-hidden className="absolute -top-1.5 right-3 h-3.5 w-1.5 rounded-xs bg-peg" />
    {text.app.name}
  </Link>
);
