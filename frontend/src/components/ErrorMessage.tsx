import { ApiError } from "@/api/ask"

/** Shows why a request failed. */
export function ErrorMessage({ error }: { error: Error }) {
  const requestNumber =
    error instanceof ApiError ? error.requestNumber : undefined
  return (
    <div role="alert" className="text-sm text-destructive">
      <p>{error.message}</p>
      {requestNumber && <p>Request number: {requestNumber}</p>}
    </div>
  )
}
