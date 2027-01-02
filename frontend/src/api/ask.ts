import type { ErrorReply } from "@/api/generated"

/** Why a request failed. The message is written for the person using the app. */
export class ApiError extends Error {
  readonly code: string
  /** The inputs that the API says are wrong. */
  readonly fields: string[]
  /** Only for errors nobody expected, to help find them in the API's log. */
  readonly requestNumber?: string

  constructor(status: number, reply: ErrorReply) {
    super(reply.message)
    this.code = reply.code
    this.fields = reply.fields ?? []
    if (status >= 500) this.requestNumber = reply.request_number
  }
}

/** No reply came from the API itself, so there is no code and no request number. */
export class Unreachable extends Error {
  constructor() {
    super("FinTrack can't be reached. Check your connection and try again.")
  }
}

function isErrorReply(error: unknown): error is ErrorReply {
  return (
    typeof error === "object" && error !== null && "request_number" in error
  )
}

/**
 * Waits for one of the generated functions, as in `ask(listAccounts())`. Gives its data, or throws
 * an ApiError or Unreachable. The generated functions return errors, and TanStack Query notices
 * only thrown ones.
 */
export async function ask<Data>(
  request: Promise<{ data?: Data; error?: unknown; response?: Response }>,
): Promise<Data> {
  const { data, error, response } = await request
  if (response && isErrorReply(error)) {
    throw new ApiError(response.status, error)
  }
  // The API always sends JSON, which arrives here as an object. Text is some other program's page.
  if (error !== undefined || typeof data !== "object") throw new Unreachable()
  return data
}
