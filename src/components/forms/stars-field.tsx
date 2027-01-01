"use client";

import { useField } from "formik";
import { LuStar } from "react-icons/lu";

import { text } from "@/content";
import { cx } from "@/lib/cx";
import { fill } from "@/lib/format";

import { GroupError } from "./fields";

const STARS = [1, 2, 3, 4, 5];

export function StarsField({ name, label }: { name: string; label: string }) {
  const [{ value }, , { setValue }] = useField<number>(name);
  return (
    <fieldset>
      <legend className="mb-1 font-semibold">{label}</legend>
      <div className="flex">
        {STARS.map((star) => (
          <label
            key={star}
            className="grid size-11 cursor-pointer place-items-center rounded-lg text-2xl has-focus-visible:outline-3 has-focus-visible:outline-primary"
          >
            <input
              type="radio"
              name={name}
              className="sr-only"
              checked={value === star}
              onChange={() => setValue(star)}
              aria-label={fill(text.review.star, { count: star })}
            />
            <LuStar
              aria-hidden
              className={cx("stroke-ink", star <= value ? "fill-peg" : "fill-transparent")}
            />
          </label>
        ))}
      </div>
      <GroupError name={name} />
    </fieldset>
  );
}
