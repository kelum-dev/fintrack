import { act, render } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import type { ReactElement } from "react"
import { createMemoryRouter } from "react-router"

import { App } from "@/App"
import { RequireLogin } from "@/auth/RequireLogin"
import { routes } from "@/routes"

/**
 * Opens the whole app at an address, as typing it into a browser would.
 * A test can add a page of its own at /test-page, which needs a login like the real ones.
 */
export function openApp(address: string, testPage?: ReactElement) {
  const router = createMemoryRouter(
    [
      {
        element: <RequireLogin />,
        children: [{ path: "/test-page", element: testPage }],
      },
      ...routes,
    ],
    { initialEntries: [address] },
  )
  render(<App router={router} />)
  return {
    user: userEvent.setup(),
    /** Follows a link to an address inside the app, which keeps what the app remembers. */
    goTo: (next: string) => act(() => router.navigate(next)),
    /** Does what the browser's Back button does. */
    goBack: () => act(() => router.navigate(-1)),
    /** The address on show, such as "/accounts?page=2". */
    address: () => {
      const { pathname, search } = router.state.location
      return pathname + search
    },
  }
}
