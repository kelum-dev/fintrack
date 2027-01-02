import type { TransactionReply } from "@/api/generated"
import { useUser } from "@/auth/login"
import { DeleteDialog } from "@/components/DeleteDialog"
import { showDate } from "@/lib/dates"
import { showAmount } from "@/money/amounts"
import { useDeleteTransfer } from "@/transfers/transfers"

type Props = {
  transferId: number
  /** Either of its two Transactions. */
  transaction: TransactionReply
  onClose: () => void
}

/** Asks before deleting a Transfer. A filter may be hiding its other row, so this mentions both. */
export function DeleteTransferDialog(props: Props) {
  const { transferId, transaction, onClose } = props
  const { base_currency } = useUser()
  const amount = transaction.amount.replace("-", "")
  const remove = useDeleteTransfer()
  return (
    <DeleteDialog
      title="Delete this Transfer?"
      warning={`${showAmount(amount, base_currency)} on ${showDate(transaction.date)}. Both of its rows will be deleted, one in each Account. This can't be undone.`}
      deleting={remove}
      onDelete={() => remove.mutate(transferId, { onSuccess: onClose })}
      onClose={onClose}
    />
  )
}
