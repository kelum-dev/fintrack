import { useQuery } from "@tanstack/react-query"

import { ask } from "@/api/ask"
import {
  addCategory,
  type CategoryChanges,
  type CategoryReply,
  changeCategory,
  deleteCategory,
  listCategories,
  type NewCategory,
} from "@/api/generated"
import { useChange } from "@/api/useChange"
import { TRANSACTIONS } from "@/transactions/transactions"

const CATEGORIES = ["categories"]

export type Kind = CategoryReply["kind"]

export const KINDS: { kind: Kind; name: string }[] = [
  { kind: "spending", name: "Spending" },
  { kind: "income", name: "Income" },
]

/** The system Categories and the User's own, by name. */
export function useCategories() {
  return useQuery({
    queryKey: CATEGORIES,
    queryFn: () => ask(listCategories()),
  })
}

export const useAddCategory = () =>
  useChange([CATEGORIES], (body: NewCategory) => ask(addCategory({ body })))

export const useChangeCategory = () =>
  useChange(
    [CATEGORIES, TRANSACTIONS],
    ({ id, ...body }: CategoryChanges & { id: number }) =>
      ask(changeCategory({ path: { category_id: id }, body })),
  )

export const useDeleteCategory = () =>
  useChange([CATEGORIES, TRANSACTIONS], (id: number) =>
    ask(deleteCategory({ path: { category_id: id } })),
  )

/** The Categories of one kind that have no parent. */
export const topLevel = (categories: CategoryReply[], kind: Kind) =>
  categories.filter(
    (category) => category.parent_id === null && category.kind === kind,
  )

export const childrenOf = (
  categories: CategoryReply[],
  parent: CategoryReply,
) => categories.filter((category) => category.parent_id === parent.id)
