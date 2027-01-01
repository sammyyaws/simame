"use client";

import { useState, type ChangeEvent } from "react";

import { Alert, Badge } from "@/components/ui/alert";
import { PageHeader, RowList } from "@/components/ui/page";
import { text } from "@/content";
import { ApiError } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { fill, formatDate, formatList } from "@/lib/format";
import type { Partner, PartnerDocument } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";

import { useUploadDocument } from "./api";
import { useOwnPartner } from "./partner-area";

const copy = text.documents;
const megabytes = (bytes: number) => Math.round((bytes / 1024 / 1024) * 10) / 10;

export const DocumentState = ({ document }: { document: PartnerDocument }) => (
  <p className="text-ink-muted">
    {document.uploaded_at
      ? fill(copy.sentOn, { date: formatDate(document.uploaded_at) })
      : copy.notSent}
    {document.url && (
      <>
        {" "}
        <a href={document.url} className="font-semibold text-primary underline underline-offset-4">
          {text.common.openFile}
        </a>
      </>
    )}
  </p>
);

function DocumentRow({
  document,
  rules,
  canUpload,
}: {
  document: PartnerDocument;
  rules: Partner["document_rules"];
  canUpload: boolean;
}) {
  const upload = useUploadDocument();
  const saved = useSaved();
  const [error, setError] = useState("");

  const send = ({ target }: ChangeEvent<HTMLInputElement>) => {
    const file = target.files?.[0];
    target.value = ""; // Lets the same file be chosen again after an error.
    if (!file) return;
    if (file.size > rules.max_bytes) {
      setError(fill(text.validation.fileSize, { size: megabytes(rules.max_bytes) }));
      return;
    }
    setError("");
    upload.mutate(
      { type: document.type, file },
      {
        onSuccess: () => saved(fill(copy.uploaded, { name: document.name })),
        onError: (failure) => {
          const field = failure instanceof ApiError ? failure.fields.file : undefined;
          setError(typeof field === "string" ? field : errorMessage(failure));
        },
      },
    );
  };

  return (
    <li className="flex flex-wrap items-center justify-between gap-4 p-4">
      <div>
        <p className="flex flex-wrap items-center gap-2 font-semibold">
          {document.name}
          <Badge tone={document.is_required && !document.uploaded_at ? "warning" : "neutral"}>
            {document.is_required ? copy.required : copy.optional}
          </Badge>
        </p>
        <DocumentState document={document} />
        {error && (
          <p role="alert" className="font-semibold text-danger">
            {error}
          </p>
        )}
      </div>
      {canUpload && (
        <label className="inline-flex min-h-11 cursor-pointer items-center rounded-lg border border-line-strong px-5 font-semibold hover:bg-surface-muted has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-primary">
          {upload.isPending ? copy.uploading : document.uploaded_at ? copy.replace : copy.upload}
          <span className="sr-only">: {document.name}</span>
          <input
            type="file"
            className="sr-only"
            accept={rules.extensions.join(",")}
            disabled={upload.isPending}
            onChange={send}
          />
        </label>
      )}
    </li>
  );
}

export function Documents() {
  const { documents, document_rules: rules, is_editable } = useOwnPartner();
  return (
    <>
      <PageHeader
        title={copy.title}
        intro={fill(copy.intro, {
          extensions: formatList(rules.extensions),
          size: megabytes(rules.max_bytes),
        })}
      />
      <div className="space-y-6">
        {!is_editable && <Alert>{text.partner.locked}</Alert>}
        <RowList>
          {documents.map((document) => (
            <DocumentRow
              key={document.type}
              document={document}
              rules={rules}
              canUpload={is_editable}
            />
          ))}
        </RowList>
      </div>
    </>
  );
}
