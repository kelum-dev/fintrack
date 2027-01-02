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
import type { Filters } from "@/transactions/filters"

const PAGE_SIZE = 50

/** The start of every page's key, so it stands for all of them. */
export const TRANSACTIONS = ["transactions"]

/**
 * What a change to a Transaction or a Transfer makes out of date. Balances are calculated from
 * them.
 */
export const AFFECTED = [TRANSACTIONS, ACCOUNTS]

/**
 * One page of the User's Transactions that match every filter, newest first. Until it arrives, the
 * list before is kept.
 */
export function useTransactions(filters: Filters, page: number) {
  return useQuery({
    queryKey: [...TRANSACTIONS, filters, page],
    queryFn: () => ask(listTransactions({ query: toQuery(filters, page) })),
    placeholderData: keepPreviousData,
  })
}

/** The API refuses an empty filter, so those that are off are left out. */
const toQuery = (filters: Filters, page: number) => ({
  text: filters.text || undefined,
  account_id: Number(filters.account_id) || undefined,
  category_id: Number(filters.category_id) || undefined,
  date_from: filters.date_from || undefined,
  date_to: filters.date_to || undefined,
  amount_min: filters.amount_min || undefined,
  amount_max: filters.amount_max || undefined,
  page,
  page_size: PAGE_SIZE,
})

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
