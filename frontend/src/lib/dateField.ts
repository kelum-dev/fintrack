import { z } from "zod"

import { today } from "@/lib/dates"

/** A date, or an empty text for none. */
export const dateField = z
  .string()
  // A browser turns a typed year of 27 into 0027.
  .regex(/^([1-9][0-9]{3}-.*)?$/, "Enter the year with four digits.")
  // A date input gives only real dates. An address can hold anything.
  .refine(
    (date) => date === "" || z.iso.date().safeParse(date).success,
    "Enter a date.",
  )

/** The day something happened, which is today at the latest. */
export const pastDateField = dateField
  .min(1, "Enter a date.")
  // As text in this order, a later date is also a greater one.
  .refine((date) => date <= today(), "The date can't be in the future.")
