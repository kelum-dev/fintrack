import { useState } from "react"
import { Link, Navigate, useSearchParams } from "react-router"

import { useAccounts } from "@/accounts/accounts"
import { ApiError } from "@/api/ask"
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
import { withPage } from "@/components/pageNumbers"
import { Button } from "@/components/ui/button"
import { showDate } from "@/lib/dates"
import { cn } from "@/lib/utils"
import { showAmount } from "@/money/amounts"
import { DeleteTransactionDialog } from "@/transactions/DeleteTransactionDialog"
import { type Filters, readFilters, writeFilters } from "@/transactions/filters"
import { TransactionDialog } from "@/transactions/TransactionDialog"
import { TransactionFilters } from "@/transactions/TransactionFilters"
import { lastPageOf, useTransactions } from "@/transactions/transactions"
import { DeleteTransferDialog } from "@/transfers/DeleteTransferDialog"
import { TransferDialog } from "@/transfers/TransferDialog"

type OpenDialog =
  | { kind: "add" }
  | { kind: "addTransfer" }
  | { kind: "edit" | "delete"; transaction: TransactionReply }

/** The page number in the address. Anything else there, such as "banana", means the first page. */
function readPage(search: URLSearchParams) {
  const typed = search.get("page") ?? ""
  return /^[1-9][0-9]{0,8}$/.test(typed) ? Number(typed) : 1
}

export function TransactionsPage() {
  const [search, setSearch] = useSearchParams()
  const filters = readFilters(search)
  const page = readPage(search)
  const transactions = useTransactions(filters, page)
  const accounts = useAccounts()
  const categories = useCategories()
  const [dialog, setDialog] = useState<OpenDialog | null>(null)

  /** Leaves out the page number, because the new list starts at its first page. */
  function filter(next: Filters) {
    const nextSearch = writeFilters(next)
    // Choosing the same filters again shouldn't need another step Back.
    const replace = nextSearch.toString() === search.toString()
    setSearch(nextSearch, { replace })
  }

  // A Transaction holds only the ids of its Account and Category, so the page needs all three.
  const queries = [transactions, accounts, categories]
  // Only a filter can name something that isn't there, such as a Category deleted since.
  const isFilterUnknown =
    transactions.error instanceof ApiError &&
    transactions.error.code === "not_found"
  const failed = queries.filter(
    (query) => query.error && !(query === transactions && isFilterUnknown),
  )
  const status = {
    isPending: queries.some((query) => query.isPending),
    error: failed[0]?.error ?? null,
    refetch: () => failed.forEach((query) => void query.refetch()),
  }
  const inUse =
    accounts.data?.filter((account) => !account.archived).length ?? 0

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Transactions</h1>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            disabled={inUse < 2 || !categories.data}
            onClick={() => setDialog({ kind: "addTransfer" })}
          >
            Add Transfer
          </Button>
          <Button
            disabled={inUse < 1 || !categories.data}
            onClick={() => setDialog({ kind: "add" })}
          >
            Add Transaction
          </Button>
        </div>
      </div>
      <LoadStatus query={status} />
      {accounts.data && inUse < 2 && (
        <p className="text-muted-foreground">
          {inUse === 0
            ? "A new Transaction needs an Account that isn't archived."
            : "A Transfer needs two Accounts that aren't archived."}{" "}
          <Link to="/accounts" className="underline underline-offset-4">
            Go to Accounts
          </Link>
        </p>
      )}
      {accounts.data && categories.data && (
        <TransactionFilters
          filters={filters}
          accounts={accounts.data}
          categories={categories.data}
          onFilter={filter}
        />
      )}
      {isFilterUnknown && (
        <p role="alert" className="text-sm text-destructive">
          The Account or Category in these filters doesn't exist.
        </p>
      )}
      {transactions.data &&
        !isFilterUnknown &&
        accounts.data &&
        categories.data && (
          <TransactionList
            page={page}
            isFiltered={writeFilters(filters).size > 0}
            found={transactions.data}
            isOutdated={transactions.isPlaceholderData}
            accounts={accounts.data}
            categories={categories.data}
            onOpen={setDialog}
          />
        )}

      {accounts.data && categories.data && dialog && (
        <PageDialog
          dialog={dialog}
          accounts={accounts.data}
          categories={categories.data}
          onClose={() => setDialog(null)}
        />
      )}
    </div>
  )
}

type DialogProps = {
  dialog: OpenDialog
  accounts: AccountReply[]
  categories: CategoryReply[]
  onClose: () => void
}

/** The dialog that is open. Either row of a Transfer opens the whole Transfer. */
function PageDialog({ dialog, accounts, categories, onClose }: DialogProps) {
  const shared = { accounts, onClose }
  if (dialog.kind === "add") {
    return <TransactionDialog categories={categories} {...shared} />
  }
  if (dialog.kind === "addTransfer") return <TransferDialog {...shared} />

  const { kind, transaction } = dialog
  const { transfer_id } = transaction
  if (kind === "edit") {
    return transfer_id === null ? (
      <TransactionDialog
        transaction={transaction}
        categories={categories}
        {...shared}
      />
    ) : (
      <TransferDialog transferId={transfer_id} {...shared} />
    )
  }
  return transfer_id === null ? (
    <DeleteTransactionDialog transaction={transaction} onClose={onClose} />
  ) : (
    <DeleteTransferDialog
      transferId={transfer_id}
      transaction={transaction}
      onClose={onClose}
    />
  )
}

type ListProps = {
  page: number
  isFiltered: boolean
  found: TransactionPage
  /** Whether `found` is still the page before, because this one hasn't arrived. */
  isOutdated: boolean
  accounts: AccountReply[]
  categories: CategoryReply[]
  onOpen: (dialog: OpenDialog) => void
}

function TransactionList(props: ListProps) {
  const { page, isFiltered, found, isOutdated } = props
  const { accounts, categories, onOpen } = props
  const [search] = useSearchParams()
  const { items, total } = found
  const lastPage = lastPageOf(total)

  // Deleting the only Transaction on the last page leads here too.
  if (page > lastPage && !isOutdated) {
    return <Navigate to={{ search: withPage(search, lastPage) }} replace />
  }
  if (total === 0 && !isOutdated) {
    return (
      <p role="status" className="text-muted-foreground">
        {isFiltered
          ? "No Transactions match these filters."
          : "You have no Transactions yet."}
      </p>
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
  // Descriptions repeat, so a screen reader needs the date too. A Transfer's two rows differ only
  // in their Account.
  const label = [description, isTransfer && account?.name, showDate(date)]
    .filter(Boolean)
    .join(", ")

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
      </div>
    </li>
  )
}
