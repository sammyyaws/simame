"use client";

import { useState } from "react";

import { Choices } from "@/components/ui/choices";
import { text } from "@/content";
import { WashingLine } from "@/features/orders/washing-line";

const copy = text.home;
const options = [
  { value: "self", label: copy.self, stages: copy.selfStages },
  { value: "rider", label: copy.rider, stages: copy.riderStages },
];

/** Shows new visitors what tracking looks like, with and without a rider. */
export function LineDemo() {
  const [current, setCurrent] = useState(options[0].value);
  const { stages } = options.find(({ value }) => value === current) ?? options[0];

  return (
    <section aria-labelledby="line-title">
      <div className="mb-10 flex flex-wrap items-center justify-between gap-4">
        <h2 id="line-title" className="text-xl">
          {copy.lineTitle}
        </h2>
        <Choices label={copy.lineChoice} options={options} value={current} onChange={setCurrent} />
      </div>
      <WashingLine key={current} steps={stages.map((label) => ({ label, isDone: true }))} />
    </section>
  );
}
