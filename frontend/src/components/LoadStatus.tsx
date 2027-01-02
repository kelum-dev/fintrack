import { ErrorMessage } from "@/components/ErrorMessage"
import { Button } from "@/components/ui/button"

type Props = {
  /** What useQuery returned. */
  query: { isPending: boolean; error: Error | null; refetch: () => unknown }
}

/** Says that a page's data is loading, or why it couldn't be read. Otherwise shows nothing. */
export function LoadStatus({ query }: Props) {
  if (query.isPending) return <p role="status">Loading…</p>
  if (!query.error) return null
  return (
    <div className="space-y-4">
      <ErrorMessage error={query.error} />
      <Button variant="outline" onClick={() => void query.refetch()}>
        Try again
      </Button>
    </div>
  )
}
