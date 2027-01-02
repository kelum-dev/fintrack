import type { FieldValues, Path, UseFormReturn } from "react-hook-form"

import { ApiError } from "@/api/ask"

/** Marks the form's fields that an API error names. ErrorMessage shows the message itself. */
export function markFields<Values extends FieldValues>(
  form: Pick<UseFormReturn<Values>, "getValues" | "setError">,
  error: Error,
) {
  if (!(error instanceof ApiError)) return
  for (const name of error.fields) {
    if (name in form.getValues()) {
      form.setError(name as Path<Values>, { type: "api" })
    }
  }
}
