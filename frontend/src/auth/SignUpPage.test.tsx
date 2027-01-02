import { screen } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { http, HttpResponse } from "msw"
import { expect, test } from "vitest"

import { api } from "@/testing/api"
import { openApp } from "@/testing/app"
import { ana, errorReply, standInForLogin } from "@/testing/login"

const PASSWORD = "plum-orbit-ladder-seven"

async function signUp(
  user: UserEvent,
  { email = ana.email, password = PASSWORD } = {},
) {
  await user.type(screen.getByLabelText("Email"), email)
  await user.type(screen.getByLabelText("Password"), password)
  await user.selectOptions(screen.getByLabelText("Base currency"), "LKR")
  await user.click(screen.getByRole("button", { name: "Sign up" }))
}

test("a person signs up and then sees Accounts", async () => {
  const login = standInForLogin()
  let sent: unknown
  api.use(
    http.post("/api/auth/register", async ({ request }) => {
      sent = await request.json()
      login.user = ana
      return HttpResponse.json(ana, { status: 201 })
    }),
  )
  const { user } = openApp("/sign-up")

  await signUp(user)

  expect(await screen.findByRole("heading", { name: "Accounts" })).toBeVisible()
  expect(screen.getByText(ana.email)).toBeVisible()
  expect(sent).toEqual({
    email: ana.email,
    password: PASSWORD,
    base_currency: "LKR",
  })
})

// No reply is prepared for these, so sending anything would show that the API can't be reached.
test("an empty form says what each field needs, and sends nothing", async () => {
  const { user } = openApp("/sign-up")

  await user.click(screen.getByRole("button", { name: "Sign up" }))

  expect(await screen.findByText("Enter your email.")).toBeVisible()
  expect(screen.getByLabelText("Email")).toHaveAccessibleDescription(
    "Enter your email.",
  )
  expect(screen.getByLabelText("Email")).toHaveFocus()
  expect(screen.getByText("Use at least 12 characters.")).toBeVisible()
  expect(screen.getByText("Choose a currency.")).toBeVisible()
  expect(screen.queryByText(/can't be reached/)).not.toBeInTheDocument()
})

test.each([
  ["an email without a full domain", { email: "ana@example" }, "Email"],
  ["a password of 11 characters", { password: "plum-orbit-" }, "Password"],
  // Each emoji is one character to the API, and two to JavaScript.
  ["a password of 6 emoji", { password: "🍑🪐🪜🌵🦊🍋" }, "Password"],
  ["a password of 129 characters", { password: "a".repeat(129) }, "Password"],
])("%s is refused before sending", async (_case, details, field) => {
  const { user } = openApp("/sign-up")

  await signUp(user, details)

  expect(screen.getByLabelText(field)).toBeInvalid()
  expect(screen.queryByText(/can't be reached/)).not.toBeInTheDocument()
})

test.each([
  ["sign_up_closed", 403, "Sign-up is turned off."],
  ["email_taken", 409, "This email is already registered."],
])("shows the API's message for %s", async (code, status, message) => {
  api.use(
    http.post("/api/auth/register", () => errorReply(status, code, message)),
  )
  const { user } = openApp("/sign-up")

  await signUp(user)

  expect(await screen.findByText(message)).toBeVisible()
  // The number is for reporting unexpected errors. These say what to do.
  expect(screen.queryByText(/request-77/)).not.toBeInTheDocument()
})

test("marks the field that the API's error names", async () => {
  api.use(
    http.post("/api/auth/register", () =>
      errorReply(422, "invalid_input", "This password is too common.", [
        "password",
      ]),
    ),
  )
  const { user } = openApp("/sign-up")

  await signUp(user)

  expect(await screen.findByText("This password is too common.")).toBeVisible()
  expect(screen.getByLabelText("Password")).toBeInvalid()
  expect(screen.getByLabelText("Email")).toBeValid()
})

test("an unexpected error shows its request number", async () => {
  api.use(
    http.post("/api/auth/register", () =>
      errorReply(500, "internal_error", "Something went wrong on our side."),
    ),
  )
  const { user } = openApp("/sign-up")

  await signUp(user)

  expect(
    await screen.findByText("Something went wrong on our side."),
  ).toBeVisible()
  expect(screen.getByText(/request-77/)).toBeVisible()
})

test("links to Log in", async () => {
  const { user } = openApp("/sign-up")

  await user.click(screen.getByRole("link", { name: "Log in" }))

  expect(await screen.findByRole("heading", { name: "Log in" })).toBeVisible()
})
