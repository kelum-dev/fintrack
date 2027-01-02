import { expect, test } from "vitest"

import { pageNumbers } from "@/components/pageNumbers"

test.each([
  ["a few pages are all listed", 2, 4, [1, 2, 3, 4]],
  ["pages far from this one are left out", 6, 20, [1, "…", 5, 6, 7, "…", 20]],
  ["at the start", 1, 20, [1, 2, "…", 20]],
  ["at the end", 20, 20, [1, "…", 19, 20]],
  ["a gap is never just one page", 4, 7, [1, 2, 3, 4, 5, 6, 7]],
])("%s", (_case, page, lastPage, shown) => {
  expect(pageNumbers(page, lastPage)).toEqual(shown)
})
