import { z } from "zod"

import { dateField } from "@/lib/dateField"
import { textField } from "@/lib/text"
import { signedAmountField } from "@/money/amountField"
import { isBelow } from "@/money/amounts"

/** The id of a chosen Account or Category. Up to 15 digits stay exact as a number. */
const idField = z.string().regex(/^([1-9][0-9]{0,14})?$/)

// The names match the API's and are used in the page's address too. Empty means no filter.
const FIELDS = {
  text: textField(500),
  account_id: idField,
  category_id: idField,
  date_from: dateField,
  date_to: dateField,
  amount_min: signedAmountField,
  amount_max: signedAmountField,
}

/** Checks what was typed. A range the wrong way round would find nothing, without saying why. */
export const filterForm = z
  .object(FIELDS)
  .refine(({ date_from, date_to }) => !date_to || date_from <= date_to, {
    path: ["date_to"],
    message: "This is before the first date.",
  })
  .refine(
    ({ amount_min, amount_max }) =>
      !amount_min || !amount_max || !isBelow(amount_max, amount_min),
    { path: ["amount_max"], message: "This is below the first amount." },
  )

export type Filters = z.output<typeof filterForm>

export const NO_FILTERS: Filters = {
  text: "",
  account_id: "",
  category_id: "",
  date_from: "",
  date_to: "",
  amount_min: "",
  amount_max: "",
}

const NAMES = Object.keys(NO_FILTERS) as (keyof Filters)[]

/** The filters in the page's address. One that makes no sense, such as "banana", counts as none. */
export function readFilters(search: URLSearchParams): Filters {
  const filters = { ...NO_FILTERS }
  for (const name of NAMES) {
    filters[name] = FIELDS[name].safeParse(search.get(name) ?? "").data ?? ""
  }
  return filters
}

/** The reverse: what the address holds for these filters. Empty ones are left out. */
export const writeFilters = (filters: Filters) =>
  new URLSearchParams(
    NAMES.filter((name) => filters[name]).map((name) => [name, filters[name]]),
  )
