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
