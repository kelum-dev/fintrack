import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { AccountOptions } from "@/accounts/AccountOptions"
import type { AccountReply, TransferReply } from "@/api/generated"
import { FormDialog } from "@/components/FormDialog"
import { FormField } from "@/components/FormField"
import { markFields } from "@/components/markFields"
import { Input } from "@/components/ui/input"
import { NativeSelect } from "@/components/ui/native-select"
import { Textarea } from "@/components/ui/textarea"
import { pastDateField } from "@/lib/dateField"
import { today } from "@/lib/dates"
import { textField } from "@/lib/text"
import { nonZeroAmountField } from "@/money/amountField"
import {
  useAddTransfer,
  useChangeTransfer,
  useTransfer,
} from "@/transfers/transfers"

// The names match the API's, so markFields can find the fields that an error names.
const transferForm = z
  .object({
    from_account_id: z.string().min(1, "Choose an Account."),
    to_account_id: z.string().min(1, "Choose an Account."),
    amount: nonZeroAmountField,
    date: pastDateField,
    note: textField(1000),
  })
  .refine(
    ({ from_account_id, to_account_id }) => from_account_id !== to_account_id,
    {
      path: ["to_account_id"],
      message: "Choose a different Account.",
    },
  )

type Typed = z.input<typeof transferForm>
type Checked = z.output<typeof transferForm>

const NEW: Typed = {
  from_account_id: "",
  to_account_id: "",
  amount: "",
  date: "",
  note: "",
}

const asTyped = (transfer: TransferReply): Typed => ({
  from_account_id: String(transfer.from_account_id),
  to_account_id: String(transfer.to_account_id),
  amount: transfer.amount,
  date: transfer.date,
  note: transfer.note ?? "",
})

type Props = {
  /** The Transfer to edit. Leave it out to add one. */
  transferId?: number
  /** Every Account, to choose from. */
  accounts: AccountReply[]
  onClose: () => void
}

/** The form for adding or editing a Transfer. Show it only while it is needed. */
export function TransferDialog({ transferId, accounts, onClose }: Props) {
  const isNew = transferId === undefined
  // A row of the list knows only its own Account, so the Transfer itself has to be fetched.
  const transfer = useTransfer(transferId)
  const form = useForm<Typed, unknown, Checked>({
    resolver: zodResolver(transferForm),
    defaultValues: { ...NEW, date: today() },
    // Fills in the form once the Transfer arrives.
    values: transfer.data && asTyped(transfer.data),
  })
  const { errors } = form.formState
  const add = useAddTransfer()
  const change = useChangeTransfer()
  const current = transfer.data && [
    transfer.data.from_account_id,
    transfer.data.to_account_id,
  ]

  function save(values: Checked) {
    const body = {
      ...values,
      from_account_id: Number(values.from_account_id),
      to_account_id: Number(values.to_account_id),
      // Null means none. The API refuses an empty text.
      note: values.note || null,
    }
    const callbacks = {
      onSuccess: onClose,
      onError: (error: Error) => markFields(form, error),
    }
    if (isNew) add.mutate(body, callbacks)
    else change.mutate({ id: transferId, ...body }, callbacks)
  }

  return (
    <FormDialog
      title={isNew ? "Add Transfer" : "Edit Transfer"}
      loading={isNew ? undefined : transfer}
      saving={isNew ? add : change}
      onSubmit={form.handleSubmit(save)}
      onClose={onClose}
    >
      <div className="grid grid-cols-2 items-start gap-4">
        <FormField label="From" problem={errors.from_account_id}>
          {(inputProps) => (
            <NativeSelect
              className="w-full"
              // Until the fields arrive, the keyboard is on Cancel.
              autoFocus={!isNew}
              {...inputProps}
              {...form.register("from_account_id", {
                // Whether To is a different Account depends on this one too.
                deps: "to_account_id",
              })}
            >
              <AccountOptions accounts={accounts} current={current} />
            </NativeSelect>
          )}
        </FormField>
        <FormField label="To" problem={errors.to_account_id}>
          {(inputProps) => (
            <NativeSelect
              className="w-full"
              {...inputProps}
              {...form.register("to_account_id")}
            >
              <AccountOptions accounts={accounts} current={current} />
            </NativeSelect>
          )}
        </FormField>
        <FormField label="Amount" problem={errors.amount}>
          {(inputProps) => (
            <Input
              inputMode="decimal"
              autoComplete="off"
              placeholder="0.00"
              {...inputProps}
              {...form.register("amount")}
            />
          )}
        </FormField>
        <FormField label="Date" problem={errors.date}>
          {(inputProps) => (
            <Input type="date" {...inputProps} {...form.register("date")} />
          )}
        </FormField>
      </div>
      <FormField label="Note (optional)" problem={errors.note}>
        {(inputProps) => (
          <Textarea {...inputProps} {...form.register("note")} />
        )}
      </FormField>
    </FormDialog>
  )
}
