import type { ComponentProps } from "react"

type Props = ComponentProps<"input"> & { label: string }

/** One choice of a few. Those with the same name belong together. */
export function RadioOption({ label, ...inputProps }: Props) {
  return (
    <label className="flex items-center gap-2">
      <input type="radio" className="accent-primary" {...inputProps} />
      {label}
    </label>
  )
}
