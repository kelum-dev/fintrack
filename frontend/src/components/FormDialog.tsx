import type { FormEventHandler, ReactNode } from "react"

import { ErrorMessage } from "@/components/ErrorMessage"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { FieldGroup } from "@/components/ui/field"

type Props = {
  title: string
  /** What saves the form, as useMutation returned it. */
  saving: { isPending: boolean; error: Error | null }
  onSubmit: FormEventHandler<HTMLFormElement>
  onClose: () => void
  /** The fields. */
  children: ReactNode
}

/** A form for adding or editing, in a dialog over the list. Show it only while it is needed. */
export function FormDialog({
  title,
  saving: { isPending, error },
  onSubmit,
  onClose,
  children,
}: Props) {
  return (
    <Dialog
      open
      // A click beside the form would lose what was typed. Escape and Cancel still close it.
      disablePointerDismissal
      // While saving, it stays open to show how that ended.
      onOpenChange={() => !isPending && onClose()}
    >
      <DialogContent
        showCloseButton={false}
        // A long form scrolls on a small screen. Otherwise its buttons could be out of reach.
        className="max-h-[calc(100dvh-2rem)] overflow-y-auto"
      >
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
        </DialogHeader>
        <form noValidate className="grid gap-4" onSubmit={onSubmit}>
          <FieldGroup>
            {children}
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
