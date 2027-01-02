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

type Props = {
  /** The question, such as "Delete Food?". */
  title: string
  /** What deleting does. */
  warning: string
  /** What deletes it, as useMutation returned it. */
  deleting: { isPending: boolean; error: Error | null }
  onDelete: () => void
  onClose: () => void
}

/** Asks before deleting. Show it only while it is needed. */
export function DeleteDialog(props: Props) {
  const { title, warning, deleting, onDelete, onClose } = props
  const { isPending, error } = deleting
  return (
    // While deleting, it stays open to show how that ended.
    <AlertDialog open onOpenChange={() => !isPending && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription className="wrap-anywhere">
            {warning}
          </AlertDialogDescription>
        </AlertDialogHeader>
        {error && <ErrorMessage error={error} />}
        <AlertDialogFooter>
          <AlertDialogCancel disabled={isPending}>Cancel</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            disabled={isPending}
            onClick={onDelete}
          >
            Delete
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
