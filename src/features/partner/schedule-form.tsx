"use client";

import { FieldArray } from "formik";
import { LuPlus, LuTrash2 } from "react-icons/lu";
import { array, boolean, object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { CheckboxField, GroupError, TextField } from "@/components/forms/fields";
import { Button } from "@/components/ui/button";
import { RowList } from "@/components/ui/page";
import { text } from "@/content";
import { useCountries } from "@/features/locations/api";
import { cx } from "@/lib/cx";
import { fill, weekdayName } from "@/lib/format";
import type { Schedule } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { requiredText, wholeNumber } from "@/lib/validation";

import { useSetSchedule } from "./api";
import { useCurrentBranch } from "./branch-pages";

const copy = text.schedule;
const DAYS_IN_WEEK = 7;
const SUGGESTED = { opens_at: "08:00", closes_at: "18:00" };

type Values = {
  daily_capacity: string;
  days: { is_open: boolean; opens_at: string; closes_at: string }[];
  special_days: { date: string; max_orders: string }[];
};

const schema = object({
  daily_capacity: wholeNumber(1),
  days: array()
    .of(
      object({
        is_open: boolean(),
        closes_at: requiredText.test(
          "after",
          text.validation.closes,
          (value, { parent }) => !parent.is_open || (value ?? "") > parent.opens_at,
        ),
        opens_at: requiredText,
      }),
    )
    .test("open", text.validation.openDay, (days) => Boolean(days?.some((day) => day.is_open))),
  special_days: array().of(object({ date: requiredText, max_orders: wholeNumber(0) })),
});

const toValues = ({ daily_capacity, hours, special_days }: Schedule): Values => ({
  daily_capacity: daily_capacity ? String(daily_capacity) : "",
  days: Array.from({ length: DAYS_IN_WEEK }, (_, weekday) => {
    const day = hours.find((item) => item.weekday === weekday);
    return {
      is_open: Boolean(day),
      opens_at: day?.opens_at.slice(0, 5) ?? SUGGESTED.opens_at,
      closes_at: day?.closes_at.slice(0, 5) ?? SUGGESTED.closes_at,
    };
  }),
  special_days: special_days.map((day) => ({ ...day, max_orders: String(day.max_orders) })),
});

const toSchedule = (values: Values): Schedule => ({
  daily_capacity: Number(values.daily_capacity),
  hours: values.days.flatMap(({ is_open, ...times }, weekday) =>
    is_open ? [{ weekday, ...times }] : [],
  ),
  special_days: values.special_days.map((day) => ({ ...day, max_orders: Number(day.max_orders) })),
});

function DayRow({ weekday, isOpen }: { weekday: number; isOpen: boolean }) {
  const day = weekdayName(weekday);
  return (
    <li
      className={cx(
        "grid items-start gap-x-4 gap-y-2 px-4 py-2 sm:grid-cols-[10rem_1fr]",
        !isOpen && "grid-cols-2",
      )}
    >
      <CheckboxField name={`days.${weekday}.is_open`} label={day} />
      {isOpen ? (
        <div className="grid grid-cols-[1fr_auto_1fr] items-start gap-3">
          <TextField
            hideLabel
            type="time"
            name={`days.${weekday}.opens_at`}
            label={fill(copy.opens, { day })}
          />
          <span aria-hidden className="leading-11">
            {copy.to}
          </span>
          <TextField
            hideLabel
            type="time"
            name={`days.${weekday}.closes_at`}
            label={fill(copy.closes, { day })}
          />
        </div>
      ) : (
        <p className="leading-11 text-ink-muted">{copy.closed}</p>
      )}
    </li>
  );
}

const SpecialDays = ({ days }: { days: Values["special_days"] }) => (
  <FieldArray name="special_days">
    {({ push, remove }) => (
      <div className="space-y-4">
        {days.map((_, index) => (
          <div key={index} className="grid grid-cols-[1fr_1fr_auto] items-start gap-3">
            <TextField name={`special_days.${index}.date`} type="date" label={copy.date} />
            <TextField
              name={`special_days.${index}.max_orders`}
              inputMode="numeric"
              label={copy.maxOrders}
            />
            <Button
              variant="outline"
              className="mt-7"
              aria-label={text.common.remove}
              onClick={() => remove(index)}
            >
              <LuTrash2 aria-hidden />
            </Button>
          </div>
        ))}
        <GroupError name="special_days" />
        <Button variant="outline" onClick={() => push({ date: "", max_orders: "0" })}>
          <LuPlus aria-hidden />
          {copy.addDay}
        </Button>
      </div>
    )}
  </FieldArray>
);

export function ScheduleForm() {
  const branch = useCurrentBranch();
  const setSchedule = useSetSchedule(branch.id);
  const saved = useSaved();
  const cities = useCountries().data?.flatMap((country) => country.cities);
  const timezone = cities?.find(({ id }) => id === branch.city)?.timezone;

  return (
    <div className="max-w-xl">
      <AppForm<Values>
        initialValues={toValues(branch.schedule)}
        schema={schema}
        submitLabel={text.common.save}
        className="space-y-8"
        onSubmit={(values) => setSchedule.mutateAsync(toSchedule(values)).then(() => saved())}
      >
        {(values) => (
          <>
            <TextField
              name="daily_capacity"
              label={copy.capacity}
              inputMode="numeric"
              className="max-w-60"
            />
            <div>
              <h2 className="text-xl">{copy.hours}</h2>
              {timezone && (
                <p className="mt-1 text-ink-muted">{fill(copy.hoursHelp, { timezone })}</p>
              )}
              <div className="mt-4 space-y-2">
                <RowList>
                  {values.days.map((day, weekday) => (
                    <DayRow key={weekday} weekday={weekday} isOpen={day.is_open} />
                  ))}
                </RowList>
                <GroupError name="days" />
              </div>
            </div>
            <div>
              <h2 className="text-xl">{copy.specialTitle}</h2>
              <p className="mt-1 mb-4 text-ink-muted">{copy.specialHelp}</p>
              <SpecialDays days={values.special_days} />
            </div>
          </>
        )}
      </AppForm>
    </div>
  );
}
