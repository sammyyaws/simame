"use client";

import { useState, type ChangeEvent } from "react";
import { LuCamera } from "react-icons/lu";

import { text } from "@/content";
import { ApiError } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { shrinkPhoto } from "@/lib/shrink-photo";

/** Opens the camera or gallery and sends the photo straight away. */
export function PhotoButton({
  onSend,
  label = text.photos.add,
}: {
  onSend: (file: File) => Promise<unknown>;
  label?: string;
}) {
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState("");

  const choose = async ({ target }: ChangeEvent<HTMLInputElement>) => {
    const file = target.files?.[0];
    if (!file) return;
    setError("");
    setIsSending(true);
    try {
      await onSend(await shrinkPhoto(file));
    } catch (failure) {
      const field = failure instanceof ApiError ? failure.fields.file : undefined;
      setError(typeof field === "string" ? field : errorMessage(failure));
    } finally {
      setIsSending(false);
      target.value = "";
    }
  };

  return (
    <div>
      <label className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-line-strong px-5 font-semibold hover:bg-surface-muted has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-primary">
        <LuCamera aria-hidden />
        {isSending ? text.photos.sending : label}
        <input
          type="file"
          accept="image/*"
          className="sr-only"
          disabled={isSending}
          onChange={choose}
        />
      </label>
      {error && (
        <p role="alert" className="mt-1 font-semibold text-danger">
          {error}
        </p>
      )}
    </div>
  );
}
