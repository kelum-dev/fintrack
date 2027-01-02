import type { AccountReply } from "@/api/generated"
import { NativeSelectOption } from "@/components/ui/native-select"

type Props = {
  accounts: AccountReply[]
  /** The ids already chosen in what is being edited. Leave it out when adding. */
  current?: number[]
}

/**
 * The Accounts that money can be recorded in, for inside a NativeSelect. Archived ones take nothing
 * new, but what is already there can stay.
 */
export function AccountOptions({ accounts, current = [] }: Props) {
  return (
    <>
      {current.length === 0 && (
        <NativeSelectOption value="">Choose an Account</NativeSelectOption>
      )}
      {accounts
        .filter(({ id, archived }) => !archived || current.includes(id))
        .map(({ id, name }) => (
          <NativeSelectOption key={id} value={id}>
            {name}
          </NativeSelectOption>
        ))}
    </>
  )
}
