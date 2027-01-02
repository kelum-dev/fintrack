import { useState } from "react"
import { Link, Navigate, useSearchParams } from "react-router"

import { useAccounts } from "@/accounts/accounts"
import type {
  AccountReply,
  CategoryReply,
  TransactionPage,
  TransactionReply,
} from "@/api/generated"
import { useUser } from "@/auth/login"
import { useCategories } from "@/categories/categories"
import { LoadStatus } from "@/components/LoadStatus"
import { PageLinks } from "@/components/PageLinks"
import { Button } from "@/components/ui/button"
import { showDate } from "@/lib/dates"
import { cn } from "@/lib/utils"
import { showAmount } from "@/money/amounts"
import { DeleteTransactionDialog } from "@/transactions/DeleteTransactionDialog"
import { TransactionDialog } from "@/transactions/TransactionDialog"
import { lastPageOf, useTransactions } from "@/transactions/transactions"

type OpenDialog =
  { kind: "add" } | { kind: "edit" | "delete"; transaction: TransactionReply }

/** The page number in the address. Anything else there, such as "banana", means the first page. */
function usePageNumber() {
  const [search] = useSearchParams()
  const typed = search.get("page") ?? ""
  return /^[1-9][0-9]{0,8}$/.test(typed) ? Number(typed) : 1
}

export function TransactionsPage() {
  const page = usePageNumber()
  const transactions = useTransactions(page)
  const accounts = useAccounts()
  const categories = useCategories()
  const [dialog, setDialog] = useState<OpenDialog | null>(null)
  const closeDialog = () => setDialog(null)

  // A Transaction holds only the ids of its Account and Category, so the page needs all three.
  const queries = [transactions, accounts, categories]
  const failed = queries.filter((query) => query.error)
  const status = {
    isPending: queries.some((query) => query.isPending),
    error: failed[0]?.error ?? null,
    refetch: () => failed.forEach((query) => void query.refetch()),
  }
  const canAdd = accounts.data?.some((account) => !account.archived) ?? false

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Transactions</h1>
        <Button
          disabled={!canAdd || !categories.data}
          onClick={() => setDialog({ kind: "add" })}
        >
          Add Transaction
        </Button>
      </div>
      <LoadStatus query={status} />
      {accounts.data && !canAdd && (
        <p className="text-muted-foreground">
          A new Transaction needs an Account that isn't archived.{" "}
          <Link to="/accounts" className="underline underline-offset-4">
            Go to Accounts
          </Link>
        </p>
      )}
      {transactions.data && accounts.data && categories.data && (
        <TransactionList
          page={page}
          found={transactions.data}
          isOutdated={transactions.isPlaceholderData}
          accounts={accounts.data}
          categories={categories.data}
          onOpen={setDialog}
        />
      )}

      {accounts.data && categories.data && dialog?.kind === "add" && (
        <TransactionDialog
          accounts={accounts.data}
          categories={categories.data}
          onClose={closeDialog}
        />
      )}
      {accounts.data && categories.data && dialog?.kind === "edit" && (
        <TransactionDialog
          transaction={dialog.transaction}
          accounts={accounts.data}
          categories={categories.data}
          onClose={closeDialog}
        />
      )}
      {dialog?.kind === "delete" && (
        <DeleteTransactionDialog
          transaction={dialog.transaction}
          onClose={closeDialog}
        />
      )}
    </div>
  )
}

type ListProps = {
  page: number
  found: TransactionPage
  /** Whether `found` is still the page before, because this one hasn't arrived. */
  isOutdated: boolean
  accounts: AccountReply[]
  categories: CategoryReply[]
  onOpen: (dialog: OpenDialog) => void
}

function TransactionList(props: ListProps) {
  const { page, found, isOutdated, accounts, categories, onOpen } = props
  const { items, total } = found
  const lastPage = lastPageOf(total)

  // Deleting the only Transaction on the last page leads here too.
  if (page > lastPage && !isOutdated) {
    return <Navigate to={{ search: `?page=${lastPage}` }} replace />
  }
  if (total === 0) {
    return (
      <p className="text-muted-foreground">You have no Transactions yet.</p>
    )
  }
  return (
    <div className="space-y-2">
      <div className="flex min-h-7 flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <p role="status" className="text-sm text-muted-foreground">
          {isOutdated
            ? "Loading…"
            : `${total.toLocaleString("en")} ${total === 1 ? "Transaction" : "Transactions"}`}
        </p>
        <PageLinks page={page} lastPage={lastPage} />
      </div>
      <ul
        aria-label="Transactions"
        className={cn("divide-y border-t", isOutdated && "opacity-50")}
      >
        {items.map((transaction) => (
          <TransactionRow
            key={transaction.id}
            transaction={transaction}
            onOpen={onOpen}
            account={accounts.find(({ id }) => id === transaction.account_id)}
            category={categories.find(
              ({ id }) => id === transaction.category_id,
            )}
          />
        ))}
      </ul>
    </div>
  )
}

type RowProps = {
  transaction: TransactionReply
  account: AccountReply | undefined
  category: CategoryReply | undefined
  onOpen: (dialog: OpenDialog) => void
}

function TransactionRow(props: RowProps) {
  const { transaction, account, category, onOpen } = props
  const { base_currency } = useUser()
  const { date, description, merchant, amount, transfer_id } = transaction
  const isTransfer = transfer_id !== null
  // Descriptions repeat, so a screen reader needs the date too.
  const label = `${description}, ${showDate(date)}`

  return (
    // In columns on a computer. On a phone: date and amount, then the description, then the rest.
    <li className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1 py-2.5 text-sm md:grid-cols-[6rem_minmax(0,1fr)_8.5rem_8.5rem_9rem_7rem]">
      <p className="text-muted-foreground tabular-nums">{showDate(date)}</p>
      <div className="order-1 col-span-2 md:order-none md:col-span-1">
        <p className="font-medium wrap-anywhere">{description}</p>
        {merchant && (
          <p className="wrap-anywhere text-muted-foreground">{merchant}</p>
        )}
      </div>
      <div className="order-2 flex flex-wrap gap-x-4 text-muted-foreground md:contents">
        <p className="wrap-anywhere">{account?.name}</p>
        <p className="wrap-anywhere">
          {!isTransfer && (category?.name ?? "No Category")}
        </p>
      </div>
      <p className="text-right tabular-nums">
        {showAmount(amount, base_currency)}
      </p>
      <div className="order-3 flex justify-end gap-1 md:order-none">
        {!isTransfer && (
          <>
            <Button
              variant="ghost"
              size="sm"
              aria-label={`Edit ${label}`}
              onClick={() => onOpen({ kind: "edit", transaction })}
            >
              Edit
            </Button>
            <Button
              variant="ghost"
              size="sm"
              aria-label={`Delete ${label}`}
              onClick={() => onOpen({ kind: "delete", transaction })}
            >
              Delete
            </Button>
          </>
        )}
      </div>
    </li>
  )
}
