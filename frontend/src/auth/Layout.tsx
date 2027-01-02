import { useMutation, useQueryClient } from "@tanstack/react-query"
import { Link, NavLink, Outlet, useNavigate } from "react-router"

import { ask } from "@/api/ask"
import { logout, type UserReply } from "@/api/generated"
import { setLoggedInUser } from "@/auth/login"
import { ErrorMessage } from "@/components/ErrorMessage"
import { Button } from "@/components/ui/button"

/** The pages in the menu. */
const PAGES = [
  { address: "/accounts", name: "Accounts" },
  { address: "/transactions", name: "Transactions" },
  { address: "/categories", name: "Categories" },
  { address: "/settings", name: "Settings" },
]

/** What surrounds every page that needs a login. */
export function Layout({ user }: { user: UserReply }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const logOut = useMutation({
    mutationFn: () => ask(logout()),
    onSuccess: async () => {
      // Leave this page first. Otherwise RequireLogin would remember its address, and the next
      // User to log in would be sent there.
      await navigate("/log-in", { flushSync: true })
      setLoggedInUser(queryClient, null)
    },
  })

  return (
    <>
      <header className="border-b">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <Link to="/accounts" className="font-semibold">
            FinTrack
          </Link>
          <nav className="flex gap-4 text-sm">
            {PAGES.map(({ address, name }) => (
              <NavLink
                key={address}
                to={address}
                className="text-muted-foreground hover:text-foreground aria-[current=page]:text-foreground"
              >
                {name}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <span className="break-all text-muted-foreground">
              {user.email}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={logOut.isPending}
              onClick={() => logOut.mutate()}
            >
              Log out
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8">
        {logOut.error && <ErrorMessage error={logOut.error} />}
        <Outlet context={user} />
      </main>
    </>
  )
}
