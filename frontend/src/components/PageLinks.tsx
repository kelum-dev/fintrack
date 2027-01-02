import { Link, useSearchParams } from "react-router"

import { pageNumbers, withPage } from "@/components/pageNumbers"
import { buttonVariants } from "@/components/ui/button"
import { cn } from "@/lib/utils"

type Props = { page: number; lastPage: number }

/** Links to the pages of a long list. The number is part of the address, as in "?page=2". */
export function PageLinks({ page, lastPage }: Props) {
  const [search] = useSearchParams()
  if (lastPage === 1) return null
  return (
    <nav aria-label="Pages" className="flex flex-wrap items-center gap-1">
      {pageNumbers(page, lastPage).map((shown, index) =>
        shown === "…" ? (
          <span key={`gap-${index}`} className="px-1 text-muted-foreground">
            …
          </span>
        ) : (
          <Link
            key={shown}
            to={{ search: withPage(search, shown) }}
            aria-label={`Page ${shown}`}
            aria-current={shown === page ? "page" : undefined}
            // cn removes the styles of every button that the variant replaces.
            className={cn(
              buttonVariants({
                variant: shown === page ? "outline" : "ghost",
                size: "sm",
              }),
            )}
          >
            {shown}
          </Link>
        ),
      )}
    </nav>
  )
}
