import { afterEach, expect, test, vi } from "vitest"

import { showDate, today } from "@/lib/dates"

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllEnvs()
})

test.each([
  ["2027-01-01", "1 Jan 2027"],
  ["2026-12-31", "31 Dec 2026"],
  ["2024-02-29", "29 Feb 2024"],
])("shows %s as %s", (date, shown) => {
  expect(showDate(date)).toBe(shown)
})

test.each(["America/New_York", "Pacific/Auckland"])(
  "a date stays the same day in %s",
  (timeZone) => {
    vi.stubEnv("TZ", timeZone)
    expect(showDate("2026-11-03")).toBe("3 Nov 2026")
  },
)

// At this moment it is still 2 January in New York, and already 3 January in Sydney.
test.each([
  ["America/New_York", "2027-01-02"],
  ["Australia/Sydney", "2027-01-03"],
])("today is the day it is in %s", (timeZone, day) => {
  vi.stubEnv("TZ", timeZone)
  vi.useFakeTimers({ now: new Date("2027-01-02T20:00:00Z") })
  expect(today()).toBe(day)
})
