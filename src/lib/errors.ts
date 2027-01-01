import { text } from "@/content";

import { ApiError } from "./api";

export function errorMessage(error: unknown) {
  if (!(error instanceof ApiError)) return text.errors.unexpected;
  if (error.code === "offline") return text.errors.offline;
  return error.message || text.errors.unavailable;
}
