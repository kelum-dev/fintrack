import { z } from "zod"

import { characters } from "@/lib/characters"

/** Text that a User types, without the spaces around it. The limit is the API's. */
export const textField = (limit: number) =>
  z
    .string()
    .trim()
    .refine(
      (text) => characters(text) <= limit,
      `Use at most ${limit} characters.`,
    )
