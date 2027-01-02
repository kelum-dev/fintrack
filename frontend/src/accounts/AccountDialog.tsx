import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { z } from "zod"

import {
  ACCOUNT_TYPE_NAMES,
  ACCOUNT_TYPES,
  useAddAccount,
  useChangeAccount,
} from "@/accounts/accounts"
import type { AccountReply } from "@/api/generated"
import { ErrorMessage } from "@/components/ErrorMessage"
import { FormField } from "@/components/FormField"
import { markFields } from "@/components/markFields"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  FieldDescription,
  FieldGroup,
  FieldLegend,
  FieldSet,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { characters } from "@/lib/characters"
import { readAmount } from "@/money/amounts"

// The names match the API's, so markFields can find the fields that an error names.
const accountForm = z.object({
  name: z
    .string()
    .trim()
    .min(1, "Enter a name.")
    .refine((text) => characters(text) <= 100, "Use at most 100 characters."),
  type: z.enum(ACCOUNT_TYPES, "Choose a type."),
  direction: z.enum(["have", "owe"]),
  opening_balance: z.string().transform((typed, context) => {
    const amount = readAmount(typed)
    if (amount !== undefined) return amount
    context.addIssue({
      code: "custom",
      message: "Enter an amount such as 1,250.00, without a minus sign.",
    })
    return z.NEVER
  }),
})

type Typed = z.input<typeof accountForm>
type Checked = z.output<typeof accountForm>

/** What the form holds at first. The sign of the opening balance becomes the direction. */
function startingValues(account: AccountReply | undefined): Partial<Typed> {
  if (!account) return { name: "", direction: "have", opening_balance: "" }
  const { name, type, opening_balance } = account
  return {
    name,
    type,
    direction: opening_balance.startsWith("-") ? "owe" : "have",
    opening_balance: opening_balance.replace("-", ""),
  }
}

type Props = {
  /** The Account to edit. Leave it out to add one. */
  account?: AccountReply
  onClose: () => void
}

/** The form for adding or editing an Account. Show it only while it is needed. */
export function AccountDialog({ account, onClose }: Props) {
  const form = useForm<Typed, unknown, Checked>({
    resolver: zodResolver(accountForm),
    defaultValues: startingValues(account),
  })
  const { errors } = form.formState
  const add = useAddAccount()
  const change = useChangeAccount()
  const { error, isPending } = account ? change : add

  function save({ direction, ...values }: Checked) {
    const body = {
      ...values,
      opening_balance:
        (direction === "owe" ? "-" : "") + values.opening_balance,
    }
    const callbacks = {
      onSuccess: onClose,
      onError: (error: Error) => markFields(form, error),
    }
    if (account) change.mutate({ id: account.id, ...body }, callbacks)
    else add.mutate(body, callbacks)
  }

  return (
    <Dialog
      open
      // A click beside the form would lose what was typed. Escape and Cancel still close it.
      disablePointerDismissal
      // While saving, it stays open to show how that ended.
      onOpenChange={() => !isPending && onClose()}
    >
      <DialogContent showCloseButton={false}>
        <DialogHeader>
          <DialogTitle>{account ? "Edit Account" : "Add Account"}</DialogTitle>
        </DialogHeader>
        <form
          noValidate
          className="grid gap-4"
          onSubmit={form.handleSubmit(save)}
        >
          <FieldGroup>
            <FormField label="Name" problem={errors.name}>
              {(inputProps) => (
                <Input
                  autoComplete="off"
                  {...inputProps}
                  {...form.register("name")}
                />
              )}
            </FormField>
            <FormField label="Type" problem={errors.type}>
              {(inputProps) => (
                <NativeSelect
                  className="w-full"
                  {...inputProps}
                  {...form.register("type")}
                >
                  <NativeSelectOption value="">
                    Choose a type
                  </NativeSelectOption>
                  {ACCOUNT_TYPES.map((type) => (
                    <NativeSelectOption key={type} value={type}>
                      {ACCOUNT_TYPE_NAMES[type]}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
              )}
            </FormField>
            <FieldSet>
              <FieldLegend variant="label">Opening balance</FieldLegend>
              <FieldDescription>
                What it held or owed before the first Transaction you record.
              </FieldDescription>
              <div className="flex flex-wrap gap-x-6 gap-y-2">
                <label className="flex items-center gap-2">
                  <input
                    type="radio"
                    value="have"
                    className="accent-primary"
                    {...form.register("direction")}
                  />
                  I have this
                </label>
                <label className="flex items-center gap-2">
                  <input
                    type="radio"
                    value="owe"
                    className="accent-primary"
                    {...form.register("direction")}
                  />
                  I owe this
                </label>
              </div>
              <FormField label="Amount" problem={errors.opening_balance}>
                {(inputProps) => (
                  <Input
                    inputMode="decimal"
                    autoComplete="off"
                    placeholder="0.00"
                    {...inputProps}
                    {...form.register("opening_balance")}
                  />
                )}
              </FormField>
            </FieldSet>
            {error && <ErrorMessage error={error} />}
          </FieldGroup>
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              disabled={isPending}
              onClick={onClose}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isPending}>
              Save
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
