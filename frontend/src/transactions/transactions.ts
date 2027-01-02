import { keepPreviousData, useQuery } from "@tanstack/react-query"

import { ACCOUNTS } from "@/accounts/accounts"
import { ask } from "@/api/ask"
import {
  addTransaction,
  changeTransaction,
  deleteTransaction,
  listTransactions,
  type NewTransaction,
  type TransactionChanges,
} from "@/api/generated"
import { useChange } from "@/api/useChange"

const PAGE_SIZE = 50

/** The start of every page's key, so it stands for all of them. */
export const TRANSACTIONS = ["transactions"]

/** What a change to a Transaction makes out of date. Balances are calculated from them. */
const AFFECTED = [TRANSACTIONS, ACCOUNTS]

/** One page of the User's Transactions, newest first. Until it arrives, the one before is kept. */
export function useTransactions(page: number) {
  return useQuery({
    queryKey: [...TRANSACTIONS, page],
    queryFn: () =>
      ask(listTransactions({ query: { page, page_size: PAGE_SIZE } })),
    placeholderData: keepPreviousData,
  })
}

export const lastPageOf = (total: number) =>
  Math.max(1, Math.ceil(total / PAGE_SIZE))

export const useAddTransaction = () =>
  useChange(AFFECTED, (body: NewTransaction) => ask(addTransaction({ body })))

export const useChangeTransaction = () =>
  useChange(AFFECTED, ({ id, ...body }: TransactionChanges & { id: number }) =>
    ask(changeTransaction({ path: { transaction_id: id }, body })),
  )

export const useDeleteTransaction = () =>
  useChange(AFFECTED, (id: number) =>
    ask(deleteTransaction({ path: { transaction_id: id } })),
  )
