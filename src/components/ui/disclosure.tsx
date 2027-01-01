import type { ReactNode } from "react";

/** Keeps a less common action out of the way until it is needed. */
export const Disclosure = ({ label, children }: { label: string; children: ReactNode }) => (
  <details>
    <summary className="min-h-11 content-center font-semibold text-primary">{label}</summary>
    <div className="pt-2 pb-4">{children}</div>
  </details>
);
