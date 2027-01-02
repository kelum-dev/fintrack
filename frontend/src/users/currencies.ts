import type { UserReply } from "@/api/generated"

export type Currency = UserReply["base_currency"]

/** Every currency the API accepts. The type check fails if one is missing or not accepted. */
export const CURRENCY_NAMES: Record<Currency, string> = {
  AUD: "Australian dollar",
  CAD: "Canadian dollar",
  CHF: "Swiss franc",
  DKK: "Danish krone",
  EUR: "Euro",
  GBP: "British pound",
  HKD: "Hong Kong dollar",
  INR: "Indian rupee",
  LKR: "Sri Lankan rupee",
  NOK: "Norwegian krone",
  NZD: "New Zealand dollar",
  SEK: "Swedish krona",
  SGD: "Singapore dollar",
  USD: "US dollar",
}

export const CURRENCIES = Object.keys(CURRENCY_NAMES) as Currency[]

/** A currency as the person reads it, such as "LKR – Sri Lankan rupee". */
export const showCurrency = (currency: Currency) =>
  `${currency} – ${CURRENCY_NAMES[currency]}`
