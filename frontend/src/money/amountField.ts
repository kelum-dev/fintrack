import { z } from "zod"

import { readAmount } from "@/money/amounts"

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
