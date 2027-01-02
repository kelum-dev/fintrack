import { expect, test } from "vitest"

import {
  isBelow,
  readAmount,
  readSignedAmount,
  showAmount,
} from "@/money/amounts"

test.each([
  ["1250.00", "LKR 1,250.00"],
  ["-4.00", "-LKR 4.00"],
  ["0.00", "LKR 0.00"],
  ["999.99", "LKR 999.99"],
  ["-1234567.89", "-LKR 1,234,567.89"],
  // A JavaScript number would show this one as ...992.00.
  ["9007199254740993.00", "LKR 9,007,199,254,740,993.00"],
])("shows %s as %s", (amount, shown) => {
  expect(showAmount(amount, "LKR")).toBe(shown)
})

test.each([
  ["1250", "1250"],
  ["1,250.00", "1250.00"],
  ["1,234,567.8", "1234567.8"],
  [" 12.50 ", "12.50"],
  ["0.05", "0.05"],
  ["999,999,999,999.99", "999999999999.99"],
])("reads %j as %s", (typed, amount) => {
  expect(readAmount(typed)).toBe(amount)
})

test.each([
  "",
  "abc",
  "1,25",
  "12,50",
  "1,2500",
  "1250,000",
  ",250",
  "1,250,",
  "1.250,00",
  // In some countries this means 0.125, so reading it as 125 would be a guess.
  "0,125",
  "12.505",
  "12.",
  ".50",
  "1.5,000",
  "-5",
  "+5",
  "1e5",
  "1 250",
  "٣",
  "1000000000000",
])("refuses %j", (typed) => {
  expect(readAmount(typed)).toBeUndefined()
})

test.each([
  ["-1,250.00", "-1250.00"],
  [" -4 ", "-4"],
  ["4.00", "4.00"],
  ["0", "0"],
])("reads %j with its sign as %s", (typed, amount) => {
  expect(readSignedAmount(typed)).toBe(amount)
})

test.each(["", "-", "--5", "5-", "+5", "-1,25", "-1000000000000"])(
  "refuses %j with its sign",
  (typed) => {
    expect(readSignedAmount(typed)).toBeUndefined()
  },
)

test.each([
  ["-10.00", "-3.00", true],
  ["-3.00", "-10.00", false],
  ["-0.50", "0.05", true],
  ["9", "10", true],
  ["4.5", "4.50", false],
  ["4.50", "4.5", false],
  ["0.9", "0.85", false],
  // JavaScript numbers can't tell these two apart.
  ["9007199254740992.00", "9007199254740993.00", true],
])("%s is below %s: %s", (amount, other, expected) => {
  expect(isBelow(amount, other)).toBe(expected)
})
