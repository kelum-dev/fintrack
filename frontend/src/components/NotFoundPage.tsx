import { Link } from "react-router"

export function NotFoundPage() {
  return (
    <main className="mx-auto max-w-md space-y-4 p-8">
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p>Nothing exists at this address.</p>
      <Link to="/accounts" className="underline underline-offset-4">
        Go to Accounts
      </Link>
    </main>
  )
}
