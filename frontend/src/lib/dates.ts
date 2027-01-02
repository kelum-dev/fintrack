// A date is a day, kept as text such as "2027-01-01". JavaScript's Date is a moment, which can fall
// on a different day in another time zone.

const MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ")

/** Turns "2027-01-01" into "1 Jan 2027". */
export function showDate(date: string): string {
  const [year, month, day] = date.split("-")
  return `${Number(day)} ${MONTHS[Number(month) - 1]} ${year}`
}

/** The day it is now where the User is, such as "2027-01-01". */
export function today(): string {
  const now = new Date()
  const twoDigits = (part: number) => String(part).padStart(2, "0")
  return [
    now.getFullYear(),
    twoDigits(now.getMonth() + 1),
    twoDigits(now.getDate()),
  ].join("-")
}
