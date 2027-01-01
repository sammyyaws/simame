"use client";

import { useState } from "react";

import { text } from "@/content";
import { cx } from "@/lib/cx";

import { Garment } from "./garments";

const copy = text.home;
const options = [
  { id: "self", label: copy.self, stages: copy.selfStages },
  { id: "rider", label: copy.rider, stages: copy.riderStages },
];

const Peg = () => <span aria-hidden className="absolute -top-2 h-5 w-1.5 rounded-xs bg-peg" />;

/** The order timeline as a washing line: one garment for each thing the customer sees. */
export function WashingLine() {
  const [current, setCurrent] = useState(options[0].id);
  const { stages } = options.find(({ id }) => id === current) ?? options[0];

  return (
    <section aria-labelledby="line-title">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h2 id="line-title" className="text-xl">
          {copy.lineTitle}
        </h2>
        <div
          role="group"
          aria-label={copy.lineChoice}
          className="flex rounded-lg border border-line-strong p-1"
        >
          {options.map((option) => (
            <button
              key={option.id}
              type="button"
              aria-pressed={option.id === current}
              onClick={() => setCurrent(option.id)}
              className={cx(
                "min-h-10 rounded-md px-3 font-semibold",
                option.id === current ? "bg-ink text-page" : "hover:bg-surface-muted",
              )}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>
      <ol
        className={cx(
          "mt-10 grid grid-cols-3 gap-y-8",
          stages.length > 6 ? "max-sm:grid-cols-4 sm:grid-cols-8" : "sm:grid-cols-6",
        )}
      >
        {stages.map((stage, index) => (
          <li key={`${current}-${stage}`} className="relative border-t-2 border-ink px-1.5 sm:px-3">
            <div className="relative mx-auto flex max-w-28 sway justify-center gap-[30%]">
              <Peg />
              <Garment index={index} />
            </div>
            <p className="mt-2 text-center text-sm leading-snug font-semibold text-balance sm:text-base">
              {stage}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}
