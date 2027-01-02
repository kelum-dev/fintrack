import type { CategoryReply } from "@/api/generated"
import { childrenOf, KINDS, topLevel } from "@/categories/categories"
import {
  NativeSelectOptGroup,
  NativeSelectOption,
} from "@/components/ui/native-select"

/** Every Category as a choice, spending and income apart. A child's name follows its parent's. */
export function CategoryOptions({
  categories,
}: {
  categories: CategoryReply[]
}) {
  return KINDS.map(({ kind, name }) => (
    <NativeSelectOptGroup key={kind} label={name}>
      {topLevel(categories, kind).flatMap((parent) => [
        <NativeSelectOption key={parent.id} value={parent.id}>
          {parent.name}
        </NativeSelectOption>,
        ...childrenOf(categories, parent).map((child) => (
          <NativeSelectOption key={child.id} value={child.id}>
            {parent.name} / {child.name}
          </NativeSelectOption>
        )),
      ])}
    </NativeSelectOptGroup>
  ))
}
