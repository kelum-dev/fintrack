import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"

import type { AccountReply, CategoryReply } from "@/api/generated"
import { CategoryOptions } from "@/categories/CategoryOptions"
import { FormField } from "@/components/FormField"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { filterForm, type Filters, NO_FILTERS } from "@/transactions/filters"

type Props = {
  /** The filters in the page's address. */
  filters: Filters
  /** Every Account and Category, to choose from. */
  accounts: AccountReply[]
  categories: CategoryReply[]
  /** Puts new filters in the address. */
  onFilter: (filters: Filters) => void
}

/** The form above the list. Nothing is looked for until Filter is chosen. */
export function TransactionFilters(props: Props) {
  const { filters, accounts, categories, onFilter } = props
  const form = useForm<Filters>({
    resolver: zodResolver(filterForm),
    defaultValues: NO_FILTERS,
    // Whenever the address changes, as Back does, the form follows it.
    values: filters,
  })
  const { errors } = form.formState

  function clear() {
    // The address may have no filters to remove, while something is typed here.
    form.reset(NO_FILTERS)
    onFilter(NO_FILTERS)
  }

  return (
    // Without noValidate, so the browser refuses a half-typed date. To this form it looks empty.
    <form
      role="search"
      aria-label="Transactions"
      className="space-y-4 rounded-lg border p-4"
      onSubmit={form.handleSubmit(onFilter)}
    >
      <div className="grid grid-cols-2 items-start gap-4 md:grid-cols-4">
        <div className="col-span-2">
          <FormField label="Description or Merchant" problem={errors.text}>
            {(inputProps) => (
              <Input
                autoComplete="off"
                {...inputProps}
                {...form.register("text")}
              />
            )}
          </FormField>
        </div>
        <FormField label="Account" problem={errors.account_id}>
          {(inputProps) => (
            <NativeSelect
              className="w-full"
              {...inputProps}
              {...form.register("account_id")}
            >
              <NativeSelectOption value="">All Accounts</NativeSelectOption>
              {/* Archived ones too, because their Transactions are in the list. */}
              {accounts.map(({ id, name }) => (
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
              <NativeSelectOption value="">All Categories</NativeSelectOption>
              <CategoryOptions categories={categories} />
            </NativeSelect>
          )}
        </FormField>
        <FormField label="Date from" problem={errors.date_from}>
          {(inputProps) => (
            <Input
              type="date"
              {...inputProps}
              {...form.register("date_from")}
            />
          )}
        </FormField>
        <FormField label="Date to" problem={errors.date_to}>
          {(inputProps) => (
            <Input type="date" {...inputProps} {...form.register("date_to")} />
          )}
        </FormField>
        <FormField label="Amount from" problem={errors.amount_min}>
          {(inputProps) => (
            <Input
              autoComplete="off"
              placeholder="-10.00"
              {...inputProps}
              {...form.register("amount_min")}
            />
          )}
        </FormField>
        <FormField label="Amount to" problem={errors.amount_max}>
          {(inputProps) => (
            <Input
              autoComplete="off"
              placeholder="-3.00"
              {...inputProps}
              {...form.register("amount_max")}
            />
          )}
        </FormField>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <p className="text-sm text-muted-foreground">
          Money out is negative. To find spending of 3 to 10, enter -10 to -3.
        </p>
        <div className="flex gap-2">
          <Button type="button" variant="ghost" onClick={clear}>
            Clear filters
          </Button>
          <Button type="submit" variant="outline">
            Filter
          </Button>
        </div>
      </div>
    </form>
  )
}
