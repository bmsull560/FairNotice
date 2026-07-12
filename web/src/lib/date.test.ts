import { describe, expect, it } from "vitest";

import { daysUntil, formatCountdown, getExpirationStatus } from "@/lib/date";

describe("date utilities", () => {
  it("calculates days until a future date", () => {
    const future = new Date();
    future.setDate(future.getDate() + 10);
    expect(daysUntil(future.toISOString())).toBe(10);
  });

  it("returns negative days for past dates", () => {
    const past = new Date();
    past.setDate(past.getDate() - 5);
    expect(daysUntil(past.toISOString())).toBeLessThan(0);
  });

  it("classifies expiration status", () => {
    const now = new Date();

    const expired = new Date(now);
    expired.setDate(expired.getDate() - 1);
    expect(getExpirationStatus(expired.toISOString())).toBe("expired");

    const critical = new Date(now);
    critical.setDate(critical.getDate() + 5);
    expect(getExpirationStatus(critical.toISOString())).toBe("critical");

    const warning = new Date(now);
    warning.setDate(warning.getDate() + 20);
    expect(getExpirationStatus(warning.toISOString())).toBe("warning");

    const active = new Date(now);
    active.setDate(active.getDate() + 60);
    expect(getExpirationStatus(active.toISOString())).toBe("active");
  });

  it("formats countdown strings", () => {
    const now = new Date();

    const today = new Date(now);
    today.setDate(today.getDate() + 0);
    expect(formatCountdown(today.toISOString())).toBe("Expires today");

    const tomorrow = new Date(now);
    tomorrow.setDate(tomorrow.getDate() + 1);
    expect(formatCountdown(tomorrow.toISOString())).toBe("1 day left");

    const future = new Date(now);
    future.setDate(future.getDate() + 5);
    expect(formatCountdown(future.toISOString())).toBe("5 days left");
  });
});
