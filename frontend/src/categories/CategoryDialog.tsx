import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { z } from "zod"

import type { CategoryReply } from "@/api/generated"
import {
  KINDS,
  topLevel,
  useAddCategory,
  useChangeCategory,
} from "@/categories/categories"
import { FormDialog } from "@/components/FormDialog"
import { FormField } from "@/components/FormField"
import { markFields } from "@/components/markFields"
import { Input } from "@/components/ui/input"
import {
  NativeSelect,
  NativeSelectOptGroup,
  NativeSelectOption,
} from "@/components/ui/native-select"
import { nameField } from "@/lib/name"

// The names match the API's, so markFields can find the fields that an error names.
const categoryForm = z.object({
  name: nameField,
  // A parent's id, or the kind of a Category that has no parent. One choice answers both
  // questions, because a child always follows its parent's kind.
  parent_id: z.string().min(1, "Choose a parent, or none."),
})

type Values = z.infer<typeof categoryForm>

type Props = {
  /** The Category to edit. Leave it out to add one. */
  category?: CategoryReply
  /** Every Category, to choose a parent from. */
  categories: CategoryReply[]
  onClose: () => void
}

/** The form for adding, renaming or moving a Category. Show it only while it is needed. */
export function CategoryDialog({ category, categories, onClose }: Props) {
  const form = useForm<Values>({
    resolver: zodResolver(categoryForm),
    defaultValues: {
      name: category?.name ?? "",
      parent_id: category ? String(category.parent_id ?? category.kind) : "",
    },
  })
  const { errors } = form.formState
  const add = useAddCategory()
  const change = useChangeCategory()

  function save({ name, parent_id: chosen }: Values) {
    const callbacks = {
      onSuccess: onClose,
      onError: (error: Error) => markFields(form, error),
    }
    const kind = KINDS.find(({ kind }) => kind === chosen)?.kind
    const parent_id = kind ? null : Number(chosen)
    if (category) change.mutate({ id: category.id, name, parent_id }, callbacks)
    else add.mutate(kind ? { name, kind } : { name, parent_id }, callbacks)
  }

  return (
    <FormDialog
      title={category ? "Edit Category" : "Add Category"}
      saving={category ? change : add}
      onSubmit={form.handleSubmit(save)}
      onClose={onClose}
    >
      <FormField label="Name" problem={errors.name}>
        {(inputProps) => (
          <Input
            autoComplete="off"
            {...inputProps}
            {...form.register("name")}
          />
        )}
      </FormField>
      <FormField label="Parent" problem={errors.parent_id}>
        {(inputProps) => (
          <NativeSelect
            className="w-full"
            {...inputProps}
            {...form.register("parent_id")}
          >
            {!category && (
              <NativeSelectOption value="">Choose a parent</NativeSelectOption>
            )}
            {KINDS.map(({ kind, name }) => (
              <NativeSelectOptGroup key={kind} label={name}>
                {/* Without a parent, an existing Category keeps the kind it has. */}
                {(!category || category.kind === kind) && (
                  <NativeSelectOption value={kind}>
                    No parent, for {kind}
                  </NativeSelectOption>
                )}
                {topLevel(categories, kind)
                  .filter((parent) => parent.id !== category?.id)
                  .map((parent) => (
                    <NativeSelectOption key={parent.id} value={parent.id}>
                      {parent.name}
                    </NativeSelectOption>
                  ))}
              </NativeSelectOptGroup>
            ))}
          </NativeSelect>
        )}
      </FormField>
    </FormDialog>
  )
}
