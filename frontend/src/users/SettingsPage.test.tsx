import { screen, waitFor, within } from "@testing-library/react"
import { delay, http, HttpResponse } from "msw"
import { expect, test } from "vitest"

import type { AccountReply } from "@/api/generated"
import { everyday, oldSavings, standInForAccounts } from "@/testing/accounts"
import { api } from "@/testing/api"
import { openApp } from "@/testing/app"
import { ana, ben, errorReply, standInForLogin } from "@/testing/login"

/** Opens Settings as Ana, whose base currency is LKR. */
function openSettings(...accounts: AccountReply[]) {
  const login = standInForLogin(ana)
  const state = standInForAccounts(...accounts)
  return { login, state, ...openApp("/settings") }
}

const findCurrency = () => screen.findByLabelText("Base currency")
const save = () => screen.getByRole("button", { name: "Save" })

test("the menu leads to Settings, which shows the User's email", async () => {
  standInForLogin(ana)
  const { user } = openApp("/accounts")

  await user.click(await screen.findByRole("link", { name: "Settings" }))

  expect(await screen.findByRole("heading", { name: "Settings" })).toBeVisible()
  expect(within(screen.getByRole("main")).getByText(ana.email)).toBeVisible()
})

test("without an Account, the base currency can be changed", async () => {
  const { user, login, state, goTo } = openSettings()
  expect(await findCurrency()).toHaveValue("LKR")

  await user.selectOptions(await findCurrency(), "EUR – Euro")
  await user.click(save())

  expect(await screen.findByText("Saved.")).toBeVisible()
  expect(await findCurrency()).toHaveValue("EUR")
  expect(login.user?.base_currency).toBe("EUR")

  // The other pages use the new one without a reload.
  state.accounts = [everyday]
  await goTo("/accounts")
  expect(await screen.findByText("EUR 1,250.00")).toBeVisible()
})

test.each([
  ["an Account", everyday],
  ["only an archived Account", oldSavings],
])("with %s, it says why the currency can't change", async (_case, account) => {
  openSettings(account)

  expect(await screen.findByText(/can't be changed/)).toBeVisible()
  expect(screen.getByText("LKR – Sri Lankan rupee")).toBeVisible()
  expect(screen.queryByLabelText("Base currency")).not.toBeInTheDocument()
  expect(screen.queryByRole("button", { name: "Save" })).toBeNull()
})

test("says it is loading until it knows whether there are Accounts", async () => {
  standInForLogin(ana)
  api.use(
    http.get("/api/accounts", async () => {
      await delay(50)
      return HttpResponse.json([])
    }),
  )
  openApp("/settings")
  await screen.findByRole("heading", { name: "Settings" })

  expect(screen.getByRole("status")).toHaveTextContent("Loading…")
  expect(screen.queryByText(/can't be changed/)).not.toBeInTheDocument()
  expect(screen.queryByLabelText("Base currency")).not.toBeInTheDocument()
  expect(await findCurrency()).toBeVisible()
  expect(screen.queryByText("Loading…")).not.toBeInTheDocument()
})

test("when the Accounts can't be read, it says so and can try again", async () => {
  standInForLogin(ana)
  api.use(
    http.get("/api/accounts", () =>
      errorReply(500, "internal_error", "Something went wrong on our side."),
    ),
  )
  const { user } = openApp("/settings")
  expect(await screen.findByText(/request-77/)).toBeVisible()
  expect(screen.queryByLabelText("Base currency")).not.toBeInTheDocument()

  standInForAccounts()
  await user.click(screen.getByRole("button", { name: "Try again" }))

  expect(await findCurrency()).toBeVisible()
  expect(screen.queryByText(/request-77/)).not.toBeInTheDocument()
})

test("an Account added elsewhere since then shows the API's refusal", async () => {
  const { user } = openSettings()
  const message = "The base currency can't change once you have an Account."
  api.use(
    http.patch("/api/users/me", () =>
      errorReply(409, "base_currency_locked", message),
    ),
  )

  await user.selectOptions(await findCurrency(), "EUR")
  await user.click(save())

  expect(await screen.findByText(message)).toBeVisible()
  expect(screen.queryByText("Saved.")).not.toBeInTheDocument()
})

test("marks the field when the API refuses the currency itself", async () => {
  const { user } = openSettings()
  api.use(
    http.patch("/api/users/me", () =>
      errorReply(422, "invalid_input", "Some fields need fixing.", [
        "base_currency",
      ]),
    ),
  )

  await user.selectOptions(await findCurrency(), "EUR")
  await user.click(save())

  expect(await screen.findByText("Some fields need fixing.")).toBeVisible()
  expect(await findCurrency()).toBeInvalid()
})

test("it no longer says Saved once another currency is chosen", async () => {
  const { user } = openSettings()
  await user.selectOptions(await findCurrency(), "EUR")
  await user.click(save())
  await screen.findByText("Saved.")

  await user.selectOptions(await findCurrency(), "USD")

  expect(screen.queryByText("Saved.")).not.toBeInTheDocument()
})

test("saving twice quickly sends one change", async () => {
  const { user } = openSettings()
  let sent = 0
  api.use(
    http.patch("/api/users/me", async () => {
      sent += 1
      await delay(50)
      return HttpResponse.json({ ...ana, base_currency: "EUR" })
    }),
  )

  await user.selectOptions(await findCurrency(), "EUR")
  await user.dblClick(save())

  await screen.findByText("Saved.")
  expect(sent).toBe(1)
})

test("a reply about a User who logged in from another tab hides the first one's data", async () => {
  const { user, login, state } = openSettings()
  await user.selectOptions(await findCurrency(), "EUR")

  login.user = ben
  state.accounts = [everyday]
  await user.click(save())

  await waitFor(() =>
    expect(within(screen.getByRole("main")).getByText(ben.email)).toBeVisible(),
  )
  // Ana had no Accounts. Ben has one, so what was kept for Ana would offer the form.
  expect(await screen.findByText(/can't be changed/)).toBeVisible()
})
