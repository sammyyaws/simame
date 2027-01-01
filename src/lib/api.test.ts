import { expect, it } from "vitest";

import { safeNext } from "@/config/routes";
import { flattenErrors } from "./api";

it("turns Django error lists into one message per field, at any depth", () => {
  expect(
    flattenErrors({
      name: ["Required.", "Too short."],
      hours: [{}, { closes_at: ["Too early."] }],
    }),
  ).toEqual({ name: "Required. Too short.", hours: [{}, { closes_at: "Too early." }] });
});

it("only follows paths on this site after sign-in", () => {
  expect(safeNext("/partner", "/")).toBe("/partner");
  for (const next of [null, "https://evil.example", "//evil.example", "/\\evil.example"])
    expect(safeNext(next, "/")).toBe("/");
});
