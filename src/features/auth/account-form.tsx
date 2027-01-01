"use client";

import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextField } from "@/components/forms/fields";
import { PageHeader } from "@/components/ui/page";
import { text } from "@/content";
import { fill } from "@/lib/format";
import { useSaved } from "@/lib/use-saved";
import { optionalEmail, requiredText } from "@/lib/validation";

import { useSession, useUpdateAccount } from "./api";

const copy = text.account;

export function AccountForm() {
  const user = useSession().data?.user;
  const update = useUpdateAccount();
  const saved = useSaved();
  if (!user) return null;

  return (
    <div className="max-w-lg">
      <PageHeader title={copy.title} intro={fill(copy.phone, { phone: user.phone })} />
      <AppForm
        initialValues={{ full_name: user.full_name, email: user.email }}
        schema={object({ full_name: requiredText, email: optionalEmail })}
        submitLabel={text.common.save}
        onSubmit={(values) => update.mutateAsync(values).then(() => saved())}
      >
        <TextField name="full_name" label={copy.fullName} autoComplete="name" />
        <TextField name="email" label={copy.email} type="email" autoComplete="email" optional />
      </AppForm>
    </div>
  );
}
