import { z } from "zod"

import { readAmount, readSignedAmount } from "@/money/amounts"

/** An amount without a sign. Gives the text that the API accepts, such as "1250.00". */
export const amountField = z.string().transform((typed, context) => {
  const amount = readAmount(typed)
  if (amount !== undefined) return amount
  context.addIssue({
    code: "custom",
    message: "Enter an amount such as 1,250.00, without a minus sign.",
  })
  return z.NEVER
})

/** The same for money that moves, which can't be nothing. */
export const nonZeroAmountField = amountField.refine(
  (amount) => /[1-9]/.test(amount),
  "The amount can't be zero.",
)

/** An amount with its sign, such as "-1250.00", or an empty text for none. */
export const signedAmountField = z.string().transform((typed, context) => {
  const amount = typed.trim() === "" ? "" : readSignedAmount(typed)
  if (amount !== undefined) return amount
  context.addIssue({
    code: "custom",
    message: "Enter an amount such as -1,250.00.",
  })
  return z.NEVER
})
