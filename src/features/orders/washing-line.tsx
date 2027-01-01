import { cx } from "@/lib/cx";

import { Garment } from "./garments";

export type LineStep = { label: string; detail?: string; isDone: boolean };

const MANY = 6;

/** Steps hung on a washing line. A garment gets its colour when the step is done. */
export function WashingLine({ steps, isSmall }: { steps: LineStep[]; isSmall?: boolean }) {
  return (
    <ol
      style={{ "--steps": steps.length } as React.CSSProperties}
      className={cx(
        "grid gap-y-8 pt-2 sm:[grid-template-columns:repeat(var(--steps),minmax(0,1fr))]",
        steps.length > MANY ? "grid-cols-4" : "grid-cols-3",
      )}
    >
      {steps.map((step, index) => (
        <li
          key={step.label}
          aria-current={step.isDone && !steps[index + 1]?.isDone ? "step" : undefined}
          className="relative border-t-2 border-ink px-1.5 sm:px-3"
        >
          <div
            className={cx(
              "relative mx-auto flex sway justify-center",
              isSmall ? "max-w-20" : "max-w-28",
            )}
          >
            <span aria-hidden className="absolute -top-2 h-5 w-1.5 rounded-xs bg-peg" />
            <Garment index={index} isColoured={step.isDone} />
          </div>
          <p
            className={cx(
              "mt-2 text-center text-sm leading-snug font-semibold text-balance sm:text-base",
              !step.isDone && "font-normal text-ink-muted",
            )}
          >
            {step.label}
          </p>
          {step.detail && (
            <p className="mt-1 text-center text-xs text-balance text-ink-muted sm:text-sm">
              {step.detail}
            </p>
          )}
        </li>
      ))}
    </ol>
  );
}
