import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { ask } from "@/api/ask"
import {
  type AccountChanges,
  type AccountReply,
  addAccount,
  changeAccount,
  deleteAccount,
  listAccounts,
  type NewAccount,
} from "@/api/generated"

const ACCOUNTS = ["accounts"]

export const ACCOUNT_TYPE_NAMES: Record<AccountReply["type"], string> = {
  checking: "Checking",
  savings: "Savings",
  credit_card: "Credit card",
  cash: "Cash",
}

export const ACCOUNT_TYPES = Object.keys(
  ACCOUNT_TYPE_NAMES,
) as AccountReply["type"][]

/** All of the User's Accounts, by name. Archived ones are included, and each page decides. */
export function useAccounts() {
  return useQuery({
    queryKey: ACCOUNTS,
    queryFn: () => ask(listAccounts({ query: { include_archived: true } })),
  })
}

/**
 * A change to Accounts. It counts as finished once the list has been fetched again, so a dialog
 * that closes then shows the new values behind it.
 */
function useAccountMutation<Input, Reply>(
  change: (input: Input) => Promise<Reply>,
) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: change,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ACCOUNTS }),
  })
}

export const useAddAccount = () =>
  useAccountMutation((body: NewAccount) => ask(addAccount({ body })))

export const useChangeAccount = () =>
  useAccountMutation(({ id, ...body }: AccountChanges & { id: number }) =>
    ask(changeAccount({ path: { account_id: id }, body })),
  )

export const useDeleteAccount = () =>
  useAccountMutation((id: number) =>
    ask(deleteAccount({ path: { account_id: id } })),
  )
