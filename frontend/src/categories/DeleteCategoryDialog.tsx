import type { CategoryReply } from "@/api/generated"
import { useDeleteCategory } from "@/categories/categories"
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

type Props = { category: CategoryReply; onClose: () => void }

/** Asks before deleting a Category. The API refuses if it has children, and says what to do. */
export function DeleteCategoryDialog({ category, onClose }: Props) {
  const { mutate, isPending, error } = useDeleteCategory()

  return (
    <AlertDialog open onOpenChange={() => !isPending && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete {category.name}?</AlertDialogTitle>
          <AlertDialogDescription>
            Its Transactions stay, without a Category. This can't be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        {error && <ErrorMessage error={error} />}
        <AlertDialogFooter>
          <AlertDialogCancel disabled={isPending}>Cancel</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            disabled={isPending}
            onClick={() => mutate(category.id, { onSuccess: onClose })}
          >
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
