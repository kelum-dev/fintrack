import { useMutation, useQuery } from "@tanstack/react-query"
import { act, screen, waitFor } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { delay, http, HttpResponse } from "msw"
import { expect, test } from "vitest"

import { ask } from "@/api/ask"
import { addAccount, listAccounts } from "@/api/generated"
import { api } from "@/testing/api"
import { openApp } from "@/testing/app"
import {
  ana,
  ben,
  errorReply,
  notLoggedIn,
  standInForLogin,
} from "@/testing/login"

/** A page that reads and changes data, as the real ones will. */
function TestPage() {
  const accounts = useQuery({
    queryKey: ["accounts"],
    queryFn: () => ask(listAccounts()),
  })
  const add = useMutation({
    mutationFn: () =>
      ask(
        addAccount({
          body: { name: "Cash", type: "cash", opening_balance: "0.00" },
        }),
      ),
  })
  return (
    <>
      <h1>Test page</h1>
      <p>{accounts.data?.map((account) => account.name).join()}</p>
      <button onClick={() => void accounts.refetch()}>Refresh</button>
      <button onClick={() => add.mutate()}>Add</button>
    </>
  )
}

/** Each User has one Account, named after them. Ben's takes a moment to arrive. */
function standInForAccounts(login: ReturnType<typeof standInForLogin>) {
  api.use(
    http.get("/api/accounts", async () => {
      if (!login.user) return notLoggedIn()
      const { id, email } = login.user
      if (id === ben.id) await delay(50)
      return HttpResponse.json([{ id, name: `Account of ${email}` }])
    }),
    http.post("/api/accounts", notLoggedIn),
  )
}

async function logIn(user: UserEvent, email: string) {
  await user.type(await screen.findByLabelText("Email"), email)
  await user.type(screen.getByLabelText("Password"), "any password")
  await user.click(screen.getByRole("button", { name: "Log in" }))
}

/** What a browser does when the person returns to the app's tab. */
function returnToTab() {
  act(() => {
    window.dispatchEvent(new Event("visibilitychange"))
  })
}

test.each(["/", "/accounts", "/categories", "/settings"])(
  "%s needs a login",
  async (page) => {
    standInForLogin()
    const { address } = openApp(page)

    expect(await screen.findByRole("heading", { name: "Log in" })).toBeVisible()
    expect(address()).toBe("/log-in")
  },
)

test("the first address shows Accounts to a User who is logged in", async () => {
  standInForLogin(ana)
  const { address } = openApp("/")

  expect(screen.getByText("Loading…")).toBeVisible()
  expect(await screen.findByRole("heading", { name: "Accounts" })).toBeVisible()
  expect(address()).toBe("/accounts")
})

test("an unknown address says so, with a way back", async () => {
  standInForLogin(ana)
  const { user } = openApp("/no-such-page")
  expect(screen.getByRole("heading", { name: "Page not found" })).toBeVisible()

  await user.click(screen.getByRole("link", { name: "Go to Accounts" }))

  expect(await screen.findByRole("heading", { name: "Accounts" })).toBeVisible()
})

test("an unexpected error shows its request number, and can be tried again", async () => {
  api.use(
    http.get("/api/users/me", () =>
      errorReply(500, "internal_error", "Something went wrong on our side."),
    ),
  )
  const { user } = openApp("/accounts")
  expect(await screen.findByText(/request-77/)).toBeVisible()

  standInForLogin(ana)
  await user.click(screen.getByRole("button", { name: "Try again" }))

  expect(await screen.findByRole("heading", { name: "Accounts" })).toBeVisible()
})

test.each([
  [
    "a page reads",
    (user: UserEvent) => user.click(screen.getByText("Refresh")),
  ],
  ["a page changes", (user: UserEvent) => user.click(screen.getByText("Add"))],
  ["the person returns to the tab", returnToTab],
])(
  "an expired login, found when %s, returns to the same page",
  async (_case, find) => {
    const login = standInForLogin(ana)
    standInForAccounts(login)
    const { user, address } = openApp("/test-page?page=2", <TestPage />)
    await screen.findByText("Account of ana@example.com")

    login.user = null
    await find(user)
    expect(await screen.findByRole("heading", { name: "Log in" })).toBeVisible()
    await logIn(user, ana.email)

    expect(
      await screen.findByRole("heading", { name: "Test page" }),
    ).toBeVisible()
    expect(address()).toBe("/test-page?page=2")
  },
)

test("logging out shows Log in, and the next User starts at Accounts", async () => {
  standInForLogin(ana)
  const { user, address } = openApp("/test-page?text=secret", <p>Ana's</p>)

  await user.click(await screen.findByRole("button", { name: "Log out" }))
  expect(await screen.findByRole("heading", { name: "Log in" })).toBeVisible()
  await logIn(user, ben.email)

  expect(await screen.findByText(ben.email)).toBeVisible()
  expect(address()).toBe("/accounts")
})

test("logging out forgets what was kept for the first User", async () => {
  const login = standInForLogin(ana)
  standInForAccounts(login)
  const { user, goTo } = openApp("/test-page", <TestPage />)
  await screen.findByText("Account of ana@example.com")

  await user.click(screen.getByRole("button", { name: "Log out" }))
  await logIn(user, ben.email)
  await screen.findByText(ben.email)
  await goTo("/test-page")

  expect(screen.getByRole("heading", { name: "Test page" })).toBeVisible()
  expect(screen.queryByText("Account of ana@example.com")).toBeNull()
  expect(await screen.findByText("Account of ben@example.com")).toBeVisible()
})

test("a late answer about the first User doesn't replace the second", async () => {
  standInForLogin(ana)
  const { user } = openApp("/accounts")
  await screen.findByText(ana.email)
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  let asked = false
  let answered = false
  api.use(
    http.get(
      "/api/users/me",
      async () => {
        asked = true
        await waiting
        answered = true
        return HttpResponse.json(ana)
      },
      { once: true },
    ),
  )

  returnToTab()
  await waitFor(() => expect(asked).toBe(true))
  await user.click(screen.getByRole("button", { name: "Log out" }))
  await logIn(user, ben.email)
  await screen.findByText(ben.email)
  answer()
  await waitFor(() => expect(answered).toBe(true))
  await act(() => delay(50))

  expect(screen.getByText(ben.email)).toBeVisible()
  expect(screen.queryByText(ana.email)).toBeNull()
})

test("works without an internet connection, if the API can be reached", async () => {
  standInForLogin()
  const { user } = openApp("/no-such-page")
  act(() => {
    window.dispatchEvent(new Event("offline"))
  })

  await user.click(screen.getByRole("link", { name: "Go to Accounts" }))
  await logIn(user, ana.email)

  expect(await screen.findByRole("heading", { name: "Accounts" })).toBeVisible()
  act(() => {
    window.dispatchEvent(new Event("online"))
  })
})

test("a failed log-out says so, and the User stays logged in", async () => {
  standInForLogin(ana)
  api.use(http.post("/api/auth/logout", () => HttpResponse.error()))
  const { user } = openApp("/accounts")

  await user.click(await screen.findByRole("button", { name: "Log out" }))

  expect(await screen.findByText(/FinTrack can't be reached/)).toBeVisible()
  expect(screen.getByRole("heading", { name: "Accounts" })).toBeVisible()
})

test("a second User never sees what was kept for the first", async () => {
  const login = standInForLogin(ana)
  standInForAccounts(login)
  const { user } = openApp("/test-page", <TestPage />)
  await screen.findByText("Account of ana@example.com")

  // Expiring, unlike logging out, returns to the same page, where a kept copy would show.
  login.user = null
  returnToTab()
  await logIn(user, ben.email)

  await screen.findByRole("heading", { name: "Test page" })
  expect(screen.queryByText("Account of ana@example.com")).toBeNull()
  expect(await screen.findByText("Account of ben@example.com")).toBeVisible()
})

test("a User who logged in from another tab never sees the first one's data", async () => {
  const login = standInForLogin(ana)
  standInForAccounts(login)
  openApp("/test-page", <TestPage />)
  await screen.findByText("Account of ana@example.com")

  login.user = ben
  returnToTab()

  await screen.findByText(ben.email)
  expect(screen.queryByText("Account of ana@example.com")).toBeNull()
  expect(await screen.findByText("Account of ben@example.com")).toBeVisible()
})
