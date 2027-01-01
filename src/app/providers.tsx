"use client";

import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { Provider } from "react-redux";

import { ApiError } from "@/lib/api";
import { makeStore } from "@/store";

const MAX_RETRIES = 2;
const FRESH_MS = 30_000;

/** Retry when the connection or server failed, never when the API said no. */
const shouldRetry = (count: number, error: Error) =>
  count < MAX_RETRIES && error instanceof ApiError && (error.status === 0 || error.status >= 500);

function makeQueryClient(): QueryClient {
  const client: QueryClient = new QueryClient({
    defaultOptions: { queries: { retry: shouldRetry, staleTime: FRESH_MS } },
    mutationCache: new MutationCache({
      // A refused change can mean the session ended, so check who is signed in.
      onError: (error) => {
        if (error instanceof ApiError && error.status === 403)
          client.invalidateQueries({ queryKey: ["session"] });
      },
    }),
  });
  return client;
}

export function Providers({ children }: { children: ReactNode }) {
  const [store] = useState(makeStore);
  const [queryClient] = useState(makeQueryClient);
  return (
    <Provider store={store}>
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    </Provider>
  );
}
