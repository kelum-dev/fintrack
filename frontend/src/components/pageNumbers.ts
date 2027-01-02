/** The address of another page of the same list. Everything else in it, such as filters, stays. */
export function withPage(search: URLSearchParams, page: number): string {
  const next = new URLSearchParams(search)
  next.set("page", String(page))
  return `?${next}`
}

/** The page numbers to offer: the first, the last and those around this one, with "…" for the rest. */
export function pageNumbers(page: number, lastPage: number): (number | "…")[] {
  const near = [page - 1, page, page + 1].filter((n) => n > 1 && n < lastPage)
  const shown: (number | "…")[] = []
  let before = 0
  for (const next of new Set([1, ...near, lastPage])) {
    // "…" in place of a single page would save nothing.
    if (next - before === 2) shown.push(before + 1)
    else if (next - before > 2) shown.push("…")
    shown.push(next)
    before = next
  }
  return shown
}
