import { useState } from "react"
import { Link } from "react-router"

import { AccountDialog } from "@/accounts/AccountDialog"
import {
  ACCOUNT_TYPE_NAMES,
  useAccounts,
  useChangeAccount,
} from "@/accounts/accounts"
import { DeleteAccountDialog } from "@/accounts/DeleteAccountDialog"
import type { AccountReply } from "@/api/generated"
import { useUser } from "@/auth/login"
import { ErrorMessage } from "@/components/ErrorMessage"
import { LoadStatus } from "@/components/LoadStatus"
import { Button } from "@/components/ui/button"
import { showAmount } from "@/money/amounts"

type OpenDialog =
  { kind: "add" } | { kind: "edit" | "delete"; account: AccountReply }

export function AccountsPage() {
  const query = useAccounts()
  const accounts = query.data
  const [dialog, setDialog] = useState<OpenDialog | null>(null)
  const closeDialog = () => setDialog(null)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Accounts</h1>
        <Button onClick={() => setDialog({ kind: "add" })}>Add Account</Button>
      </div>
      <LoadStatus query={query} />
      {accounts && <AccountList accounts={accounts} onOpen={setDialog} />}

      {dialog?.kind === "add" && <AccountDialog onClose={closeDialog} />}
      {dialog?.kind === "edit" && (
        <AccountDialog account={dialog.account} onClose={closeDialog} />
      )}
      {dialog?.kind === "delete" && (
        <DeleteAccountDialog account={dialog.account} onClose={closeDialog} />
      )}
    </div>
  )
}

type ListProps = {
  accounts: AccountReply[]
  onOpen: (dialog: OpenDialog) => void
}

function AccountList({ accounts, onOpen }: ListProps) {
  const [showArchived, setShowArchived] = useState(false)
  const change = useChangeAccount()
  const shown = accounts.filter((account) => showArchived || !account.archived)

  if (accounts.length === 0) {
    return (
      <p className="text-muted-foreground">
        You have no Accounts yet. Add the places where you hold money, such as a
        checking account or cash.
      </p>
    )
  }
  return (
    <div className="space-y-4">
      {accounts.some((account) => account.archived) && (
        <label className="flex w-fit items-center gap-2 text-sm">
          <input
            type="checkbox"
            className="accent-primary"
            checked={showArchived}
            onChange={(event) => setShowArchived(event.target.checked)}
          />
          Show archived
        </label>
      )}
      {change.error && <ErrorMessage error={change.error} />}
      {shown.length === 0 && (
        <p className="text-muted-foreground">All your Accounts are archived.</p>
      )}
      <ul className="divide-y">
        {shown.map((account) => (
          <AccountRow
            key={account.id}
            account={account}
            isChanging={change.isPending}
            onArchive={(archived) =>
              change.mutate({ id: account.id, archived })
            }
            onOpen={onOpen}
          />
        ))}
      </ul>
    </div>
  )
}

type RowProps = {
  account: AccountReply
  isChanging: boolean
  onArchive: (archived: boolean) => void
  onOpen: (dialog: OpenDialog) => void
}

function AccountRow({ account, isChanging, onArchive, onOpen }: RowProps) {
  const { base_currency } = useUser()
  const { name, archived } = account
  const archiveLabel = archived ? "Restore" : "Archive"

  return (
    <li className="flex flex-wrap items-center gap-x-6 gap-y-2 py-3">
      <div className="min-w-0 flex-1 basis-40">
        <p className="font-medium wrap-anywhere">
          <Link
            to={`/transactions?account_id=${account.id}`}
            className="underline-offset-4 hover:underline"
          >
            {name}
          </Link>
        </p>
        <p className="flex gap-2 text-sm text-muted-foreground">
          <span>{ACCOUNT_TYPE_NAMES[account.type]}</span>
          {archived && (
            <span className="rounded-md bg-muted px-1.5">Archived</span>
          )}
        </p>
      </div>
      <p className="tabular-nums">
        {showAmount(account.balance, base_currency)}
      </p>
      {/* Each label names the Account, because a screen reader may read a button by itself. */}
      <div className="flex gap-1">
        <Button
          variant="ghost"
          size="sm"
          aria-label={`Edit ${name}`}
          onClick={() => onOpen({ kind: "edit", account })}
        >
          Edit
        </Button>
        <Button
          variant="ghost"
          size="sm"
          // The same width for both words keeps the balances in line.
          className="min-w-18"
          aria-label={`${archiveLabel} ${name}`}
          disabled={isChanging}
          onClick={() => onArchive(!archived)}
        >
          {archiveLabel}
        </Button>
        <Button
          variant="ghost"
          size="sm"
          aria-label={`Delete ${name}`}
          onClick={() => onOpen({ kind: "delete", account })}
        >
          Delete
        </Button>
      </div>
    </li>
  )
}
