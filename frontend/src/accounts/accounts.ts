import { useQuery } from "@tanstack/react-query"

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
import { useChange } from "@/api/useChange"

/** The key of the Accounts, whose balances follow their Transactions. */
export const ACCOUNTS = ["accounts"]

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

export const useAddAccount = () =>
  useChange([ACCOUNTS], (body: NewAccount) => ask(addAccount({ body })))

export const useChangeAccount = () =>
  useChange([ACCOUNTS], ({ id, ...body }: AccountChanges & { id: number }) =>
    ask(changeAccount({ path: { account_id: id }, body })),
  )

export const useDeleteAccount = () =>
  useChange([ACCOUNTS], (id: number) =>
    ask(deleteAccount({ path: { account_id: id } })),
  )
