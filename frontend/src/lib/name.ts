import { z } from "zod"

import { characters } from "@/lib/characters"

/** The name of something the User adds, with the API's limits. */
export const nameField = z
  .string()
  .trim()
  .min(1, "Enter a name.")
  .refine((text) => characters(text) <= 100, "Use at most 100 characters.")
