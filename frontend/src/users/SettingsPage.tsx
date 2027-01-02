import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useForm } from "react-hook-form"

import { useAccounts } from "@/accounts/accounts"
import { ask } from "@/api/ask"
import { changeMe, type UserChanges } from "@/api/generated"
import { setLoggedInUser, useUser } from "@/auth/login"
import { ErrorMessage } from "@/components/ErrorMessage"
import { FormField } from "@/components/FormField"
import { markFields } from "@/components/markFields"
import { Button } from "@/components/ui/button"
import { NativeSelect } from "@/components/ui/native-select"
import { showCurrency } from "@/users/currencies"
import { CurrencyOptions } from "@/users/CurrencyOptions"

export function SettingsPage() {
  const { email, base_currency } = useUser()
  // Archived Accounts are included, and they lock the currency too.
  const { data: accounts, error, refetch } = useAccounts()
  const canChange = accounts?.length === 0

  return (
    <div className="max-w-md space-y-6">
      <h1 className="text-2xl font-semibold">Settings</h1>
      <dl className="space-y-6 text-sm">
        <div className="space-y-1">
          <dt className="font-medium">Email</dt>
          <dd className="break-all">{email}</dd>
        </div>
        {!canChange && (
          <div className="space-y-1">
            <dt className="font-medium">Base currency</dt>
            <dd>{showCurrency(base_currency)}</dd>
          </div>
        )}
      </dl>
      {canChange && <BaseCurrencyForm />}
      {accounts && !canChange && (
        <p className="text-sm text-muted-foreground">
          The base currency can't be changed while you have an Account, even an
          archived one, because its amounts are already in this currency.
        </p>
      )}
      {error && (
        <div className="space-y-4">
          <ErrorMessage error={error} />
          <Button variant="outline" onClick={() => void refetch()}>
            Try again
          </Button>
        </div>
      )}
      {!accounts && !error && <p role="status">Loading…</p>}
    </div>
  )
}

function BaseCurrencyForm() {
  const { base_currency } = useUser()
  const queryClient = useQueryClient()
  // `values`, unlike `defaultValues`, follows the User when a change is saved. Nothing needs
  // checking before sending, because every choice in the list is a currency the API accepts.
  const form = useForm<UserChanges>({ values: { base_currency } })
  const { errors, isDirty } = form.formState
  const change = useMutation({
    mutationFn: (body: UserChanges) => ask(changeMe({ body })),
    onSuccess: (user) => setLoggedInUser(queryClient, user),
    onError: (error) => markFields(form, error),
  })

  return (
    <form
      noValidate
      className="space-y-4"
      onSubmit={form.handleSubmit((values) => change.mutate(values))}
    >
      <FormField label="Base currency" problem={errors.base_currency}>
        {(inputProps) => (
          <NativeSelect
            className="w-full"
            {...inputProps}
            {...form.register("base_currency")}
          >
            <CurrencyOptions />
          </NativeSelect>
        )}
      </FormField>
      <p className="text-sm text-muted-foreground">
        All your amounts will be in this currency. You can change it until you
        add your first Account.
      </p>
      {change.error && <ErrorMessage error={change.error} />}
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={change.isPending}>
          Save
        </Button>
        {change.isSuccess && !isDirty && (
          <p role="status" className="text-sm">
            Saved.
          </p>
        )}
      </div>
    </form>
  )
}
