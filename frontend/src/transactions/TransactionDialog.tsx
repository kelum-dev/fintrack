import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { z } from "zod"

import type {
  AccountReply,
  CategoryReply,
  TransactionReply,
} from "@/api/generated"
import { childrenOf, KINDS, topLevel } from "@/categories/categories"
import { FormDialog } from "@/components/FormDialog"
import { FormField } from "@/components/FormField"
import { markFields } from "@/components/markFields"
import { RadioOption } from "@/components/RadioOption"
import { FieldLegend, FieldSet } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  NativeSelect,
  NativeSelectOptGroup,
  NativeSelectOption,
} from "@/components/ui/native-select"
import { Textarea } from "@/components/ui/textarea"
import { today } from "@/lib/dates"
import { textField } from "@/lib/text"
import { amountField } from "@/money/amountField"
import {
  useAddTransaction,
  useChangeTransaction,
} from "@/transactions/transactions"

// The names match the API's, so markFields can find the fields that an error names.
const transactionForm = z.object({
  direction: z.enum(["out", "in"]),
  amount: amountField.refine(
    (amount) => /[1-9]/.test(amount),
    "The amount can't be zero.",
  ),
  date: z
    .string()
    .min(1, "Enter a date.")
    // A browser turns a typed year of 27 into 0027.
    .regex(/^([1-9][0-9]{3}-.*)?$/, "Enter the year with four digits.")
    // As text in this order, a later date is also a greater one.
    .refine((date) => date <= today(), "The date can't be in the future."),
  description: textField(500).min(1, "Enter a description."),
  merchant: textField(100),
  account_id: z.string().min(1, "Choose an Account."),
  category_id: z.string(),
  note: textField(1000),
})

type Typed = z.input<typeof transactionForm>
type Checked = z.output<typeof transactionForm>

/** What the form holds at first. The sign of the amount becomes the direction. */
function startingValues(transaction: TransactionReply | undefined): Typed {
  const { amount = "", merchant, category_id, note } = transaction ?? {}
  return {
    direction: !transaction || amount.startsWith("-") ? "out" : "in",
    amount: amount.replace("-", ""),
    date: transaction?.date ?? today(),
    description: transaction?.description ?? "",
    merchant: merchant ?? "",
    account_id: String(transaction?.account_id ?? ""),
    category_id: String(category_id ?? ""),
    note: note ?? "",
  }
}

type Props = {
  /** The Transaction to edit. Leave it out to add one. */
  transaction?: TransactionReply
  /** Every Account and Category, to choose from. */
  accounts: AccountReply[]
  categories: CategoryReply[]
  onClose: () => void
}

/** The form for adding or editing a Transaction. Show it only while it is needed. */
export function TransactionDialog(props: Props) {
  const { transaction, accounts, categories, onClose } = props
  const form = useForm<Typed, unknown, Checked>({
    resolver: zodResolver(transactionForm),
    defaultValues: startingValues(transaction),
  })
  const { errors } = form.formState
  const add = useAddTransaction()
  const change = useChangeTransaction()

  function save({ direction, ...values }: Checked) {
    const body = {
      ...values,
      amount: (direction === "out" ? "-" : "") + values.amount,
      account_id: Number(values.account_id),
      // Null means none. The API refuses an empty text.
      merchant: values.merchant || null,
      category_id: values.category_id ? Number(values.category_id) : null,
      note: values.note || null,
    }
    const callbacks = {
      onSuccess: onClose,
      onError: (error: Error) => markFields(form, error),
    }
    if (transaction) change.mutate({ id: transaction.id, ...body }, callbacks)
    else add.mutate(body, callbacks)
  }

  return (
    <FormDialog
      title={transaction ? "Edit Transaction" : "Add Transaction"}
      saving={transaction ? change : add}
      onSubmit={form.handleSubmit(save)}
      onClose={onClose}
    >
      <FieldSet>
        <FieldLegend className="sr-only">Direction</FieldLegend>
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          <RadioOption
            label="Money out"
            value="out"
            {...form.register("direction")}
          />
          <RadioOption
            label="Money in"
            value="in"
            {...form.register("direction")}
          />
        </div>
      </FieldSet>
      <div className="grid grid-cols-2 items-start gap-4">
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
      <FormField label="Description" problem={errors.description}>
        {(inputProps) => (
          <Input
            autoComplete="off"
            {...inputProps}
            {...form.register("description")}
          />
        )}
      </FormField>
      <FormField label="Merchant (optional)" problem={errors.merchant}>
        {(inputProps) => (
          <Input
            autoComplete="off"
            {...inputProps}
            {...form.register("merchant")}
          />
        )}
      </FormField>
      <div className="grid grid-cols-2 items-start gap-4">
        <FormField label="Account" problem={errors.account_id}>
          {(inputProps) => (
            <NativeSelect
              className="w-full"
              {...inputProps}
              {...form.register("account_id")}
            >
              {!transaction && (
                <NativeSelectOption value="">
                  Choose an Account
                </NativeSelectOption>
              )}
              {accounts
                // An existing Transaction can stay in an archived Account.
                .filter(
                  ({ id, archived }) =>
                    !archived || id === transaction?.account_id,
                )
                .map(({ id, name }) => (
                  <NativeSelectOption key={id} value={id}>
                    {name}
                  </NativeSelectOption>
                ))}
            </NativeSelect>
          )}
        </FormField>
        <FormField label="Category" problem={errors.category_id}>
          {(inputProps) => (
            <NativeSelect
              className="w-full"
              {...inputProps}
              {...form.register("category_id")}
            >
              <NativeSelectOption value="">No Category</NativeSelectOption>
              <CategoryOptions categories={categories} />
            </NativeSelect>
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

/** Both kinds, whatever the direction: money in under a spending Category is a Refund. */
function CategoryOptions({ categories }: { categories: CategoryReply[] }) {
  return KINDS.map(({ kind, name }) => (
    <NativeSelectOptGroup key={kind} label={name}>
      {topLevel(categories, kind).flatMap((parent) => [
        <NativeSelectOption key={parent.id} value={parent.id}>
          {parent.name}
        </NativeSelectOption>,
        ...childrenOf(categories, parent).map((child) => (
          <NativeSelectOption key={child.id} value={child.id}>
            {parent.name} / {child.name}
          </NativeSelectOption>
        )),
      ])}
    </NativeSelectOptGroup>
  ))
}
