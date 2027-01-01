"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { object, string } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { TextField } from "@/components/forms/fields";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/page";
import { routes, safeNext } from "@/config/routes";
import { text } from "@/content";
import { errorMessage } from "@/lib/errors";
import { fill } from "@/lib/format";
import { phone as phoneSchema } from "@/lib/validation";
import { useAppDispatch } from "@/store";
import { notify } from "@/store/notices";

import { ADMIN_ROLES, hasRole, useSendCode, useSignIn, type CodeSent } from "./api";

const copy = text.auth;

function PhoneStep({ onSent }: { onSent: (sent: CodeSent) => void }) {
  const sendCode = useSendCode();
  return (
    <>
      <PageHeader title={copy.title} intro={copy.intro} />
      <AppForm
        initialValues={{ phone: "" }}
        schema={object({ phone: phoneSchema })}
        submitLabel={copy.sendCode}
        onSubmit={async ({ phone }) => onSent(await sendCode.mutateAsync(phone))}
      >
        <TextField
          name="phone"
          label={copy.phone}
          hint={copy.phoneHint}
          type="tel"
          autoComplete="tel"
        />
      </AppForm>
    </>
  );
}

function ResendButton({ phone, resend_after }: CodeSent) {
  const [seconds, setSeconds] = useState(resend_after);
  const sendCode = useSendCode();
  const dispatch = useAppDispatch();

  useEffect(() => {
    if (seconds <= 0) return;
    const timer = setTimeout(() => setSeconds(seconds - 1), 1000);
    return () => clearTimeout(timer);
  }, [seconds]);

  const resend = () =>
    sendCode.mutate(phone, {
      onSuccess: () => {
        setSeconds(resend_after);
        dispatch(notify(copy.resent));
      },
      onError: (error) => dispatch(notify(errorMessage(error), "danger")),
    });

  return (
    <Button variant="plain" disabled={seconds > 0} busy={sendCode.isPending} onClick={resend}>
      {seconds > 0 ? fill(copy.resendIn, { seconds }) : copy.resend}
    </Button>
  );
}

function CodeStep({ sent, onChangePhone }: { sent: CodeSent; onChangePhone: () => void }) {
  const router = useRouter();
  const next = useSearchParams().get("next");
  const signIn = useSignIn();
  const wrongLength = fill(text.validation.code, { length: sent.code_length });
  const schema = object({
    code: string()
      .trim()
      .required(wrongLength)
      .matches(new RegExp(`^\\d{${sent.code_length}}$`), wrongLength),
  });

  return (
    <>
      <PageHeader title={copy.codeTitle} intro={fill(copy.codeSent, { phone: sent.phone })} />
      <AppForm
        initialValues={{ code: "" }}
        schema={schema}
        submitLabel={copy.verify}
        onSubmit={async ({ code }) => {
          const { user } = await signIn.mutateAsync({ phone: sent.phone, code: code.trim() });
          const home = hasRole(user, ADMIN_ROLES) ? routes.adminOrders : routes.laundries;
          router.replace(safeNext(next, home));
        }}
      >
        <TextField
          name="code"
          label={copy.code}
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={sent.code_length}
          autoFocus
        />
      </AppForm>
      <div className="mt-4 flex flex-wrap gap-x-6">
        <ResendButton {...sent} />
        <Button variant="plain" onClick={onChangePhone}>
          {copy.changePhone}
        </Button>
      </div>
    </>
  );
}

export function SignInForm() {
  const [sent, setSent] = useState<CodeSent | null>(null);
  return sent ? (
    <CodeStep sent={sent} onChangePhone={() => setSent(null)} />
  ) : (
    <PhoneStep onSent={setSent} />
  );
}
