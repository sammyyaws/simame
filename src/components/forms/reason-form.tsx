"use client";

import { object } from "yup";

import { requiredText } from "@/lib/validation";

import { AppForm } from "./app-form";
import { TextAreaField } from "./fields";

/** Asks why before doing something the other side will read about. */
export const ReasonForm = ({
  label,
  submitLabel,
  onSubmit,
}: {
  label: string;
  submitLabel: string;
  onSubmit: (reason: string) => Promise<unknown>;
}) => (
  <AppForm
    initialValues={{ reason: "" }}
    schema={object({ reason: requiredText })}
    submitLabel={submitLabel}
    onSubmit={({ reason }) => onSubmit(reason)}
  >
    <TextAreaField name="reason" label={label} />
  </AppForm>
);
