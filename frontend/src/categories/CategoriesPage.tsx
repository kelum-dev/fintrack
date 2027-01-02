import { useState } from "react"

import type { CategoryReply } from "@/api/generated"
import {
  childrenOf,
  KINDS,
  topLevel,
  useCategories,
} from "@/categories/categories"
import { CategoryDialog } from "@/categories/CategoryDialog"
import { DeleteCategoryDialog } from "@/categories/DeleteCategoryDialog"
import { LoadStatus } from "@/components/LoadStatus"
import { Button } from "@/components/ui/button"

type OpenDialog =
  { kind: "add" } | { kind: "edit" | "delete"; category: CategoryReply }

export function CategoriesPage() {
  const query = useCategories()
  const categories = query.data
  const [dialog, setDialog] = useState<OpenDialog | null>(null)
  const closeDialog = () => setDialog(null)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Categories</h1>
        <Button
          disabled={!categories}
          onClick={() => setDialog({ kind: "add" })}
        >
          Add Category
        </Button>
      </div>
      <LoadStatus query={query} />
      {categories && (
        <>
          <p className="text-sm text-muted-foreground">
            Categories without buttons come with FinTrack and can't be changed.
          </p>
          <div className="grid gap-x-12 gap-y-8 md:grid-cols-2">
            {KINDS.map(({ kind, name }) => (
              <section key={kind} aria-label={name}>
                <h2 className="border-b pb-2 text-lg font-semibold">{name}</h2>
                <ul className="divide-y">
                  {topLevel(categories, kind).map((category) => (
                    <li key={category.id} className="py-1.5">
                      <CategoryRow category={category} onOpen={setDialog} />
                      <Children
                        categories={childrenOf(categories, category)}
                        onOpen={setDialog}
                      />
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>
        </>
      )}

      {categories && dialog?.kind === "add" && (
        <CategoryDialog categories={categories} onClose={closeDialog} />
      )}
      {categories && dialog?.kind === "edit" && (
        <CategoryDialog
          category={dialog.category}
          categories={categories}
          onClose={closeDialog}
        />
      )}
      {dialog?.kind === "delete" && (
        <DeleteCategoryDialog
          category={dialog.category}
          onClose={closeDialog}
        />
      )}
    </div>
  )
}

type ChildrenProps = {
  categories: CategoryReply[]
  onOpen: (dialog: OpenDialog) => void
}

function Children({ categories, onOpen }: ChildrenProps) {
  if (categories.length === 0) return null
  return (
    <ul className="pl-6 text-muted-foreground">
      {categories.map((category) => (
        <li key={category.id}>
          <CategoryRow category={category} onOpen={onOpen} />
        </li>
      ))}
    </ul>
  )
}

type RowProps = {
  category: CategoryReply
  onOpen: (dialog: OpenDialog) => void
}

function CategoryRow({ category, onOpen }: RowProps) {
  const { name, system } = category
  return (
    // The same height with and without buttons.
    <div className="flex min-h-8 items-center gap-4">
      <p className="min-w-0 flex-1 wrap-anywhere">{name}</p>
      {!system && (
        <div className="flex gap-1">
          <Button
            variant="ghost"
            size="sm"
            aria-label={`Edit ${name}`}
            onClick={() => onOpen({ kind: "edit", category })}
          >
            Edit
          </Button>
          <Button
            variant="ghost"
            size="sm"
            aria-label={`Delete ${name}`}
            onClick={() => onOpen({ kind: "delete", category })}
          >
            Delete
          </Button>
        </div>
      )}
    </div>
  )
}
