"use client";

import { getIn, useField, useFormikContext } from "formik";
import { useId, type ComponentProps, type ReactNode } from "react";

import { text } from "@/content";
import { cx } from "@/lib/cx";
import { currencySymbol } from "@/lib/money";

const control =
  "min-h-11 w-full rounded-lg border bg-surface px-3 text-ink disabled:bg-surface-muted disabled:text-ink-muted";

type Shared = {
  name: string;
  label: string;
  hint?: string;
  optional?: boolean;
  /** Keep the label for screen readers only, when the layout already shows it. */
  hideLabel?: boolean;
  className?: string;
};

/** Connects a control to Formik, and its label, hint and error to the control. */
function useControl(name: string, hint?: string) {
  const id = useId();
  const [field, meta] = useField(name);
  const { errors, submitCount } = useFormikContext();
  const found = getIn(errors, name);
  const error = (meta.touched || submitCount > 0) && typeof found === "string" ? found : undefined;
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ");
  return {
    id,
    error,
    props: {
      ...field,
      id,
      "aria-invalid": Boolean(error),
      "aria-describedby": described || undefined,
      className: cx(control, error ? "border-danger" : "border-line-strong"),
    },
  };
}

function FieldFrame({
  id,
  label,
  hint,
  error,
  optional,
  hideLabel,
  className,
  children,
}: Omit<Shared, "name"> & { id: string; error?: string; children: ReactNode }) {
  return (
    <div className={cx("min-w-0", className)}>
      <label htmlFor={id} className={hideLabel ? "sr-only" : "mb-1 block font-semibold"}>
        {label}
        {optional && <span className="font-normal text-ink-muted"> ({text.common.optional})</span>}
      </label>
      {children}
      {hint && (
        <p id={`${id}-hint`} className="mt-1 text-sm text-ink-muted">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="mt-1 text-sm font-semibold text-danger">
          {error}
        </p>
      )}
    </div>
  );
}

export function TextField({
  name,
  label,
  hint,
  optional,
  hideLabel,
  className,
  prefix,
  ...input
}: Shared & Omit<ComponentProps<"input">, "name" | "className" | "prefix"> & { prefix?: string }) {
  const { id, error, props } = useControl(name, hint);
  return (
    <FieldFrame {...{ id, label, hint, error, optional, hideLabel, className }}>
      {prefix ? (
        <div className="flex items-center gap-2">
          <span aria-hidden className="text-ink-muted">
            {prefix}
          </span>
          <input {...props} {...input} />
        </div>
      ) : (
        <input {...props} {...input} />
      )}
    </FieldFrame>
  );
}

export const MoneyField = ({ currency, ...props }: Shared & { currency: string }) => (
  <TextField {...props} prefix={currencySymbol(currency)} inputMode="decimal" autoComplete="off" />
);

export function TextAreaField({ name, label, hint, optional, hideLabel, className }: Shared) {
  const { id, error, props } = useControl(name, hint);
  return (
    <FieldFrame {...{ id, label, hint, error, optional, hideLabel, className }}>
      <textarea {...props} rows={4} className={cx(props.className, "py-2")} />
    </FieldFrame>
  );
}

export type Option = { value: string; label: string };

export function SelectField({
  name,
  label,
  hint,
  optional,
  hideLabel,
  className,
  options,
  ...select
}: Shared & { options: Option[] } & Omit<ComponentProps<"select">, "name" | "className">) {
  const { id, error, props } = useControl(name, hint);
  return (
    <FieldFrame {...{ id, label, hint, error, optional, hideLabel, className }}>
      <select {...props} {...select}>
        <option value="" disabled>
          {text.common.choose}
        </option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </FieldFrame>
  );
}

export function CheckboxField({
  name,
  label,
  className,
}: Pick<Shared, "name" | "label" | "className">) {
  const [field] = useField({ name, type: "checkbox" });
  return (
    <label className={cx("flex min-h-11 items-center gap-3 font-semibold", className)}>
      <input {...field} type="checkbox" className="size-5 shrink-0 accent-primary" />
      {label}
    </label>
  );
}

/** For errors about a whole group, such as "open on at least one day". */
export function GroupError({ name }: { name: string }) {
  const { errors, submitCount } = useFormikContext();
  const error = getIn(errors, name);
  if (!submitCount || typeof error !== "string") return null;
  return <p className="text-sm font-semibold text-danger">{error}</p>;
}
