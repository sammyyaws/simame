"use client";

import { Form, Formik, type FormikErrors, type FormikValues } from "formik";
import type { ReactNode } from "react";
import type { ISchema } from "yup";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api";
import { errorMessage } from "@/lib/errors";

type Props<V extends FormikValues> = {
  initialValues: V;
  schema?: ISchema<unknown>;
  onSubmit: (values: V) => Promise<unknown>;
  submitLabel: string;
  disabled?: boolean;
  className?: string;
  children: ReactNode | ((values: V, errors: FormikErrors<V>) => ReactNode);
};

/**
 * Every form uses this. It checks the values, saves them, and puts the API's messages
 * next to the fields they belong to. Anything without a field shows above the button.
 */
export function AppForm<V extends FormikValues>({
  initialValues,
  schema,
  onSubmit,
  submitLabel,
  disabled,
  className = "space-y-5",
  children,
}: Props<V>) {
  return (
    <Formik
      initialValues={initialValues}
      validationSchema={schema}
      onSubmit={async (values, helpers) => {
        helpers.setStatus(undefined);
        try {
          await onSubmit(values);
        } catch (error) {
          if (error instanceof ApiError) helpers.setErrors(error.fields as FormikErrors<V>);
          helpers.setStatus(errorMessage(error));
        }
      }}
    >
      {({ values, errors, status, isSubmitting }) => (
        <Form noValidate>
          <fieldset disabled={disabled} className={className}>
            {typeof children === "function" ? children(values, errors) : children}
            {status && <Alert tone="danger">{status}</Alert>}
            {!disabled && (
              <Button type="submit" busy={isSubmitting}>
                {submitLabel}
              </Button>
            )}
          </fieldset>
        </Form>
      )}
    </Formik>
  );
}
