import { expect, test } from "vitest";

import { formatDate, todayInIndia } from "./dates";

test("today changes at midnight in India", () => {
  expect(todayInIndia(new Date("2026-12-23T18:29:59Z"))).toBe("2026-12-23");
  expect(todayInIndia(new Date("2026-12-23T18:30:00Z"))).toBe("2026-12-24");
});

test("dates are shown in a readable form", () => {
  expect(formatDate("2026-12-23")).toBe("23 Dec 2026");
  expect(formatDate("2026-01-01")).toBe("1 Jan 2026");
});
