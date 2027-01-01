const API_ROOT = "/api/v1";
const CSRF_COOKIE = "csrftoken";

export type FieldErrors = { [name: string]: string | FieldErrors | (FieldErrors | string)[] };

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly fields: FieldErrors = {},
  ) {
    super(message);
  }
}

/** Django sends a list of messages per field; forms want one string, at any depth. */
export function flattenErrors(value: unknown): FieldErrors[string] {
  if (Array.isArray(value)) {
    return value.every((item) => typeof item === "string")
      ? value.join(" ")
      : value.map((item) => flattenErrors(item) as FieldErrors | string);
  }
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value).map(([name, item]) => [name, flattenErrors(item)]),
    );
  }
  return String(value);
}

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith(`${CSRF_COOKIE}=`));
  return cookie?.slice(CSRF_COOKIE.length + 1) ?? "";
}

type Options = { method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"; body?: unknown };

export async function api<T>(path: string, { method = "GET", body }: Options = {}): Promise<T> {
  const headers = new Headers({ Accept: "application/json" });
  const isForm = body instanceof FormData;
  if (method !== "GET") headers.set("X-CSRFToken", csrfToken());
  if (body !== undefined && !isForm) headers.set("Content-Type", "application/json");

  let response: Response;
  try {
    response = await fetch(API_ROOT + path, {
      method,
      headers,
      credentials: "same-origin",
      body: isForm ? body : body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("", 0, "offline");
  }

  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (response.ok && data !== null) return data as T;
  const error = data?.error;
  throw new ApiError(
    error?.message ?? "",
    response.status,
    error?.code ?? "unavailable",
    flattenErrors(error?.fields ?? {}) as FieldErrors,
  );
}
