import type { CategoryReply } from "@/api/generated"
import { useDeleteCategory } from "@/categories/categories"
import { DeleteDialog } from "@/components/DeleteDialog"

type Props = { category: CategoryReply; onClose: () => void }

/** Asks before deleting a Category. The API refuses if it has children, and says what to do. */
export function DeleteCategoryDialog({ category, onClose }: Props) {
  const remove = useDeleteCategory()
  return (
    <DeleteDialog
      title={`Delete ${category.name}?`}
      warning="Its Transactions stay, without a Category. This can't be undone."
      deleting={remove}
      onDelete={() => remove.mutate(category.id, { onSuccess: onClose })}
      onClose={onClose}
    />
  )
}
