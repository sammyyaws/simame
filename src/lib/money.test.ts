import { describe, expect, it } from "vitest";

import { formatMoney, fromInput, toInput } from "./money";

describe("money", () => {
  it("converts without rounding errors", () => {
    expect(fromInput("19.99", "GHS")).toBe(1999);
    expect(fromInput("5", "GHS")).toBe(500);
    expect(toInput(1999, "GHS")).toBe("19.99");
    for (let amount = 0; amount < 20000; amount += 1)
      expect(fromInput(toInput(amount, "GHS"), "GHS")).toBe(amount);
  });

  it("follows the currency's own decimals", () => {
    expect(fromInput("500", "XOF")).toBe(500);
    expect(fromInput("500.50", "XOF")).toBeNull();
  });

  it("refuses text that is not an amount", () => {
    for (const value of ["", "-1", "1.234", "1e3", "abc"])
      expect(fromInput(value, "GHS")).toBeNull();
  });

  it("writes the currency", () => {
    expect(formatMoney(800, "GHS")).toContain("8.00");
  });
});
