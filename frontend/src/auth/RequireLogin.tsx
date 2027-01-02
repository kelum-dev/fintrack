import { Navigate, useLocation } from "react-router"

import { Layout } from "@/auth/Layout"
import { useLoggedInUser } from "@/auth/login"
import type { LogInState } from "@/auth/LogInPage"
import { ErrorMessage } from "@/components/ErrorMessage"
import { Button } from "@/components/ui/button"

/**
 * Shows the page inside it to a logged-in User, and Log in to anyone else. This only decides what
 * to draw. What protects the data is the API, which refuses to send it without a login.
 */
export function RequireLogin() {
  const { data: user, error, refetch } = useLoggedInUser()
  const { pathname, search, hash } = useLocation()

  if (user) {
    // The key makes React start the page afresh if a different User logs in from another tab.
    return <Layout key={user.id} user={user} />
  }
  if (user === null) {
    const state: LogInState = { returnTo: pathname + search + hash }
    return <Navigate to="/log-in" state={state} replace />
  }
  return (
    <main className="mx-auto max-w-md space-y-4 p-8">
      {error ? (
        <>
          <ErrorMessage error={error} />
          <Button onClick={() => void refetch()}>Try again</Button>
        </>
      ) : (
        <p role="status">Loading…</p>
      )}
    </main>
  )
}
