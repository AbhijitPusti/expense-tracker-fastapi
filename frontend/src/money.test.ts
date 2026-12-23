import { expect, test } from "vitest";

import { formatRupees, parseRupees, toRupeesInput } from "./money";

test.each([
  ["1.15", 115], // 1.15 * 100 would give 114.99999999999999
  ["125", 12500],
  ["125.5", 12550],
  ["0.01", 1],
  [" 99.99 ", 9999],
  ["1,25,000.50", 12500050],
  ["125,000", 12500000],
  ["10000000000", 10 ** 12], // the largest amount allowed
])("reads %s", (text, paise) => {
  expect(parseRupees(text)).toBe(paise);
});

test.each([
  "", "abc", "0", "0.00", "-5", "10.555", "1.", ".5", "1e3", "₹5", "1,50", "1,,000",
  "10000000000.01",
])("refuses %j", (text) => {
  expect(parseRupees(text)).toBeNull();
});

test.each([
  [0, "₹0.00"],
  [5, "₹0.05"],
  [12550, "₹125.50"],
  [12500050, "₹1,25,000.50"],
])("shows %i paise as %s", (paise, text) => {
  expect(formatRupees(paise)).toBe(text);
});

test("an amount survives being put in the form and read back", () => {
  for (const paise of [1, 99, 100, 115, 12500050, 10 ** 12]) {
    expect(parseRupees(toRupeesInput(paise))).toBe(paise);
  }
});
