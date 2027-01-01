import { useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";

import { endpoints } from "@/config/endpoints";
import { api } from "@/lib/api";
import type { Role, User } from "@/lib/types";

type Session = { user: User | null };
export type CodeSent = { phone: string; code_length: number; resend_after: number };

const sessionKey = ["session"];

export const ADMIN_ROLES: Role[] = ["administrator", "super_administrator"];

export const hasRole = (user: User | null | undefined, roles: Role[]) =>
  Boolean(user?.roles.some((role) => roles.includes(role)));

/** Change who is signed in, and forget everything loaded for the previous person. */
function switchUser(client: QueryClient, session: Session) {
  client.removeQueries({ predicate: (query) => query.queryKey[0] !== sessionKey[0] });
  client.setQueryData(sessionKey, session);
}

export const useSession = () =>
  useQuery({ queryKey: sessionKey, queryFn: () => api<Session>(endpoints.session) });

export const useSendCode = () =>
  useMutation({
    mutationFn: (phone: string) =>
      api<CodeSent>(endpoints.loginCode, { method: "POST", body: { phone } }),
  });

export function useSignIn() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: { phone: string; code: string }) =>
      api<Session>(endpoints.session, { method: "POST", body }),
    onSuccess: (session) => switchUser(client, session),
  });
}

export function useSignOut() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>(endpoints.session, { method: "DELETE" }),
    onSuccess: () => switchUser(client, { user: null }),
  });
}

export function useUpdateAccount() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: Pick<User, "full_name" | "email">) =>
      api<User>(endpoints.me, { method: "PATCH", body }),
    onSuccess: (user) => client.setQueryData<Session>(sessionKey, { user }),
  });
}
