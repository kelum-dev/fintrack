// Amounts stay text from the API to the screen and back. JavaScript's numbers are approximate, so
// turning an amount into one could change it.

import type { Currency } from "@/users/currencies"

/** Turns "-1250.00" into "-LKR 1,250.00". */
export function showAmount(amount: string, currency: Currency): string {
  const sign = amount.startsWith("-") ? "-" : ""
  const [whole = "", decimals] = amount.replace("-", "").split(".")
  // Puts a comma wherever the digits that follow can be divided into groups of three.
  const grouped = whole.replace(/\B(?=([0-9]{3})+$)/g, ",")
  return `${sign}${currency} ${grouped}${decimals ? `.${decimals}` : ""}`
}

// Digits without commas, or with one between every three. The first group can't start with a
// zero, because "0,125" is how some countries write 0.125.
const TYPED_AMOUNT = /^([0-9]+|[1-9][0-9]{0,2}(,[0-9]{3})+)(\.[0-9]{1,2})?$/

/**
 * Turns a typed "1,250.00" into "1250.00", which the API accepts. Gives undefined for anything
 * unclear, including a minus sign: forms ask for the direction separately.
 */
export function readAmount(typed: string): string | undefined {
  const text = typed.trim()
  if (!TYPED_AMOUNT.test(text)) return undefined
  const amount = text.replaceAll(",", "")
  // The API takes amounts below one trillion.
  return /^[0-9]{13}/.test(amount) ? undefined : amount
}

/** The same for an amount that may have a minus sign in front, as in "-1,250.00". */
export function readSignedAmount(typed: string): string | undefined {
  const text = typed.trim()
  if (!text.startsWith("-")) return readAmount(text)
  const amount = readAmount(text.slice(1))
  return amount && `-${amount}`
}

/** A BigInt is a whole number of any size, and always exact. */
function inCents(amount: string): bigint {
  const [whole = "", decimals = ""] = amount.split(".")
  return BigInt(whole + decimals.padEnd(2, "0"))
}

/** Whether one amount is less than another, so "-10.00" is below "-3.00". */
export const isBelow = (amount: string, other: string) =>
  inCents(amount) < inCents(other)
