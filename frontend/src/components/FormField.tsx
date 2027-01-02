import { type ReactNode, useId } from "react"
import type { FieldError as Problem } from "react-hook-form"

import { Field, FieldError, FieldLabel } from "@/components/ui/field"

type InputProps = {
  id: string
  "aria-invalid": boolean
  "aria-describedby": string | undefined
}

type Props = {
  label: string
  /** What is wrong, from react-hook-form. The field is marked even if there is no message. */
  problem: Problem | undefined
  /** Draws the input. The props connect it to its label and message, also for screen readers. */
  children: (inputProps: InputProps) => ReactNode
}

/** One input of a form, with its label and what is wrong with it. */
export function FormField({ label, problem, children }: Props) {
  const id = useId()
  const messageId = `${id}-message`
  return (
    <Field data-invalid={problem !== undefined}>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      {children({
        id,
        "aria-invalid": problem !== undefined,
        "aria-describedby": problem?.message ? messageId : undefined,
      })}
      <FieldError id={messageId}>{problem?.message}</FieldError>
    </Field>
  )
}
