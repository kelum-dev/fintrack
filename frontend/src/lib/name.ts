import { textField } from "@/lib/text"

/** The name of something the User adds, with the API's limits. */
export const nameField = textField(100).min(1, "Enter a name.")
