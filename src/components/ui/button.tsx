import Link from "next/link";
import type { ComponentProps } from "react";

import { cx } from "@/lib/cx";

const variants = {
  primary: "bg-primary text-on-primary hover:bg-primary-hover",
  peg: "bg-peg text-on-peg hover:underline",
  outline: "border border-line-strong text-ink hover:bg-surface-muted",
  danger: "border border-danger text-danger hover:bg-danger-soft",
  plain: "text-primary underline-offset-4 hover:underline",
};

type Look = { variant?: keyof typeof variants };

const look = (variant: keyof typeof variants, className?: string) =>
  cx(
    "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg text-center font-semibold",
    variant !== "plain" && "px-5",
    variants[variant],
    className,
  );

export function Button({
  variant = "primary",
  busy = false,
  className,
  disabled,
  type = "button",
  ...props
}: ComponentProps<"button"> & Look & { busy?: boolean }) {
  return (
    <button
      type={type}
      disabled={disabled || busy}
      aria-busy={busy}
      className={cx(look(variant, className), "disabled:opacity-55")}
      {...props}
    />
  );
}

export function ButtonLink({
  variant = "primary",
  className,
  ...props
}: ComponentProps<typeof Link> & Look) {
  return <Link className={look(variant, className)} {...props} />;
}
