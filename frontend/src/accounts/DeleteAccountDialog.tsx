import { useChangeAccount, useDeleteAccount } from "@/accounts/accounts"
import { ApiError } from "@/api/ask"
import type { AccountReply } from "@/api/generated"
import { ErrorMessage } from "@/components/ErrorMessage"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"

type Props = { account: AccountReply; onClose: () => void }

/**
 * Asks before deleting an Account. The list doesn't say which Accounts have Transactions, so this
 * finds out by trying: the API refuses, and archiving is offered instead.
 */
export function DeleteAccountDialog({ account, onClose }: Props) {
  const remove = useDeleteAccount()
  const change = useChangeAccount()
  const isPending = remove.isPending || change.isPending
  const error = change.error ?? remove.error
  const hasTransactions =
    remove.error instanceof ApiError &&
    remove.error.code === "account_has_transactions"

  return (
    <AlertDialog open onOpenChange={() => !isPending && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete {account.name}?</AlertDialogTitle>
          {!hasTransactions && (
            <AlertDialogDescription>
              This can't be undone.
            </AlertDialogDescription>
          )}
        </AlertDialogHeader>
        {error && <ErrorMessage error={error} />}
        {hasTransactions && account.archived && (
          <p className="text-sm">It is already archived.</p>
        )}
        <AlertDialogFooter>
          <AlertDialogCancel disabled={isPending}>Cancel</AlertDialogCancel>
          {!hasTransactions && (
            <AlertDialogAction
              variant="destructive"
              disabled={isPending}
              onClick={() => remove.mutate(account.id, { onSuccess: onClose })}
            >
              Delete
            </AlertDialogAction>
          )}
          {hasTransactions && !account.archived && (
            <AlertDialogAction
              disabled={isPending}
              onClick={() =>
                change.mutate(
                  { id: account.id, archived: true },
                  { onSuccess: onClose },
                )
              }
            >
              Archive instead
            </AlertDialogAction>
          )}
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
