import { z } from "zod"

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
