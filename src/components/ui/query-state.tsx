"use client";

import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { text } from "@/content";
import { errorMessage } from "@/lib/errors";

import { Alert } from "./alert";
import { Button } from "./button";

export const Loading = () => (
  <p role="status" className="py-12 text-ink-muted">
    {text.common.loading}
  </p>
);

/** Shows loading and error states once, so every page only writes its success state. */
export function QueryState<T>({
  query,
  children,
}: {
  query: UseQueryResult<T>;
  children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return children(query.data);
  if (query.isPending) return <Loading />;
  return (
    <Alert tone="danger">
      <p>{errorMessage(query.error)}</p>
      <Button variant="outline" className="mt-3" onClick={() => query.refetch()}>
        {text.common.retry}
      </Button>
    </Alert>
  );
}
