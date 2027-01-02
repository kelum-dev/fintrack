import { screen } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { http, HttpResponse } from "msw"
import { expect, test } from "vitest"

import { api } from "@/testing/api"
import { openApp } from "@/testing/app"
import { ana, errorReply, standInForLogin } from "@/testing/login"

async function logIn(user: UserEvent) {
  await user.type(await screen.findByLabelText("Email"), ana.email)
  await user.type(screen.getByLabelText("Password"), "any password")
  await user.click(screen.getByRole("button", { name: "Log in" }))
}

test("a User who opened Log in directly then sees Accounts", async () => {
  standInForLogin()
  const { user, address } = openApp("/log-in")

  await logIn(user)

  expect(await screen.findByRole("heading", { name: "Accounts" })).toBeVisible()
  expect(address()).toBe("/accounts")
})

test("a User who asked for another page then sees that page", async () => {
  standInForLogin()
  const { user, address } = openApp("/test-page?page=2", <h1>Page two</h1>)

  await logIn(user)

  expect(await screen.findByRole("heading", { name: "Page two" })).toBeVisible()
  expect(address()).toBe("/test-page?page=2")
})

test("a wrong password shows the API's message and stays on Log in", async () => {
  api.use(
    http.post("/api/auth/login", () =>
      errorReply(401, "login_failed", "Incorrect email or password."),
    ),
  )
  const { user, address } = openApp("/log-in")

  await logIn(user)

  expect(await screen.findByText("Incorrect email or password.")).toBeVisible()
  expect(address()).toBe("/log-in")
  expect(screen.getByLabelText("Email")).toHaveValue(ana.email)
})

test("an empty form says what each field needs", async () => {
  const { user } = openApp("/log-in")

  await user.click(screen.getByRole("button", { name: "Log in" }))

  expect(await screen.findByText("Enter your email.")).toBeVisible()
  expect(screen.getByText("Enter your password.")).toBeVisible()
  expect(screen.queryByText(/can't be reached/)).not.toBeInTheDocument()
})

test.each([
  ["the connection fails", () => HttpResponse.error()],
  // What Vite answers when the API isn't running.
  ["the API isn't running", () => new HttpResponse(null, { status: 502 })],
  // What Vite answers for an address that is neither a file nor under /api.
  ["something else answers", () => HttpResponse.html("<!doctype html>")],
])("says so when %s", async (_case, reply) => {
  api.use(http.post("/api/auth/login", reply))
  const { user } = openApp("/log-in")

  await logIn(user)

  expect(await screen.findByText(/FinTrack can't be reached/)).toBeVisible()
})
