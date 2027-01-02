import type { TransactionReply } from "@/api/generated"
import { useUser } from "@/auth/login"
import { DeleteDialog } from "@/components/DeleteDialog"
import { showDate } from "@/lib/dates"
import { showAmount } from "@/money/amounts"
import { useDeleteTransaction } from "@/transactions/transactions"

type Props = { transaction: TransactionReply; onClose: () => void }

/** Asks before deleting a Transaction, and says which one, because descriptions repeat. */
export function DeleteTransactionDialog({ transaction, onClose }: Props) {
  const { base_currency } = useUser()
  const { id, description, amount, date } = transaction
  const remove = useDeleteTransaction()
  return (
    <DeleteDialog
      title="Delete this Transaction?"
      warning={`${description}, ${showAmount(amount, base_currency)} on ${showDate(date)}. This can't be undone.`}
      deleting={remove}
      onDelete={() => remove.mutate(id, { onSuccess: onClose })}
      onClose={onClose}
    />
  )
}
