import { formatCurrency, formatPercent, formatQuantity } from "@/lib/format";

describe("format utilities (portfolio display calculations)", () => {
  it("formats currency to two decimal places with a $ sign", () => {
    expect(formatCurrency(10000)).toBe("$10,000.00");
    expect(formatCurrency(-42.5)).toBe("-$42.50");
  });

  it("formats percent with an explicit + sign for gains", () => {
    expect(formatPercent(3.456)).toBe("+3.46%");
    expect(formatPercent(-3.456)).toBe("-3.46%");
    expect(formatPercent(0)).toBe("0.00%");
  });

  it("formats fractional share quantities without trailing zeros", () => {
    expect(formatQuantity(10)).toBe("10");
    expect(formatQuantity(1.5)).toBe("1.5");
    expect(formatQuantity(0.1234)).toBe("0.1234");
  });
});
