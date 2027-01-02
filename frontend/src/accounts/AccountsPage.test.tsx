import { screen, waitFor, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { delay, http, HttpResponse } from "msw"
import { expect, test } from "vitest"

import type { AccountReply } from "@/api/generated"
import {
  everyday,
  oldSavings,
  standInForAccounts,
  visa,
} from "@/testing/accounts"
import { api } from "@/testing/api"
import { openApp } from "@/testing/app"
import { ana, errorReply, standInForLogin } from "@/testing/login"

/** Opens Accounts as Ana, whose base currency is LKR. */
function openAccounts(...accounts: AccountReply[]) {
  standInForLogin(ana)
  const state = standInForAccounts(...accounts)
  return { state, ...openApp("/accounts") }
}

/** The list item of one Account. */
async function row(name: string) {
  const item = (await screen.findByText(name)).closest("li")
  expect(item).not.toBeNull()
  return item!
}

const button = (name: string) => screen.getByRole("button", { name })

async function fillIn(
  user: UserEvent,
  details: { name?: string; type?: string; owed?: boolean; amount?: string },
) {
  const { name, type, owed, amount } = details
  if (name !== undefined) {
    await user.clear(screen.getByLabelText("Name"))
    if (name) await user.type(screen.getByLabelText("Name"), name)
  }
  if (type) await user.selectOptions(screen.getByLabelText("Type"), type)
  if (owed !== undefined) {
    await user.click(screen.getByLabelText(owed ? "I owe this" : "I have this"))
  }
  if (amount !== undefined) {
    await user.clear(screen.getByLabelText("Amount"))
    if (amount) await user.type(screen.getByLabelText("Amount"), amount)
  }
}

test("lists each Account's name, type and current balance", async () => {
  openAccounts(everyday, visa)

  const first = within(await row("Everyday"))
  expect(first.getByText("Checking")).toBeVisible()
  expect(first.getByText("LKR 1,250.00")).toBeVisible()
  const second = within(await row("Visa"))
  expect(second.getByText("Credit card")).toBeVisible()
  expect(second.getByText("-LKR 304.00")).toBeVisible()
})

test("says it is loading, and only then that there are no Accounts", async () => {
  standInForLogin(ana)
  api.use(
    http.get("/api/accounts", async () => {
      await delay(50)
      return HttpResponse.json([])
    }),
  )
  openApp("/accounts")
  await screen.findByRole("heading", { name: "Accounts" })

  expect(screen.getByRole("status")).toHaveTextContent("Loading…")
  expect(screen.queryByText(/no Accounts yet/)).not.toBeInTheDocument()
  expect(await screen.findByText(/no Accounts yet/)).toBeVisible()
  expect(screen.queryByRole("status")).not.toBeInTheDocument()
})

test("a failed list doesn't look empty, and can be tried again", async () => {
  standInForLogin(ana)
  api.use(
    http.get("/api/accounts", () =>
      errorReply(500, "internal_error", "Something went wrong on our side."),
    ),
  )
  const { user } = openApp("/accounts")
  expect(await screen.findByText(/request-77/)).toBeVisible()
  expect(screen.queryByText(/no Accounts yet/)).not.toBeInTheDocument()

  standInForAccounts(everyday)
  await user.click(button("Try again"))

  expect(await screen.findByText("Everyday")).toBeVisible()
  expect(screen.queryByText(/request-77/)).not.toBeInTheDocument()
})

test("adds an Account with money in it", async () => {
  const { user, state } = openAccounts()

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await fillIn(user, { name: " Wallet ", type: "Cash", amount: "1,250.00" })
  await user.click(button("Save"))

  expect(
    within(await row("Wallet")).getByText("LKR 1,250.00"),
  ).toBeInTheDocument()
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  expect(state.sent).toEqual([
    { name: "Wallet", type: "cash", opening_balance: "1250.00" },
  ])
})

test("adds an Account that is owed, without typing a minus sign", async () => {
  const { user, state } = openAccounts()

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await fillIn(user, {
    name: "Visa",
    type: "Credit card",
    owed: true,
    amount: "300",
  })
  await user.click(button("Save"))

  expect(await screen.findByText("-LKR 300.00")).toBeInTheDocument()
  expect(state.sent).toEqual([
    { name: "Visa", type: "credit_card", opening_balance: "-300" },
  ])
})

test("an Account can be added with the keyboard alone", async () => {
  const { user, state } = openAccounts()
  const add = await screen.findByRole("button", { name: "Add Account" })

  add.focus()
  await user.keyboard("{Enter}")
  await waitFor(() => expect(screen.getByLabelText("Name")).toHaveFocus())
  await user.keyboard("Wallet{Tab}")
  expect(screen.getByLabelText("Type")).toHaveFocus()
  await user.selectOptions(screen.getByLabelText("Type"), "Cash")
  await user.keyboard("{Tab}")
  expect(screen.getByLabelText("I have this")).toHaveFocus()
  await user.keyboard("{ArrowDown}{Tab}")
  expect(screen.getByLabelText("Amount")).toHaveFocus()
  await user.keyboard("20{Enter}")

  await row("Wallet")
  expect(state.sent).toEqual([
    { name: "Wallet", type: "cash", opening_balance: "-20" },
  ])
  await waitFor(() => expect(add).toHaveFocus())
})

test("an empty form says what each field needs, and sends nothing", async () => {
  const { user, state } = openAccounts()

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await user.click(button("Save"))

  expect(await screen.findByText("Enter a name.")).toBeInTheDocument()
  expect(screen.getByLabelText("Name")).toHaveAccessibleDescription(
    "Enter a name.",
  )
  expect(screen.getByLabelText("Type")).toHaveAccessibleDescription(
    "Choose a type.",
  )
  expect(screen.getByLabelText("Amount")).toBeInvalid()
  expect(state.sent).toEqual([])
})

test.each([
  ["a name of spaces", { name: "  " }, "Name"],
  ["a name of 101 characters", { name: "a".repeat(101) }, "Name"],
  ["1,25", { amount: "1,25" }, "Amount"],
  ["a minus sign", { amount: "-5" }, "Amount"],
])("%s is refused before sending", async (_case, details, field) => {
  const { user, state } = openAccounts()

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await fillIn(user, { name: "Wallet", type: "Cash", amount: "5", ...details })
  await user.click(button("Save"))

  await waitFor(() => expect(screen.getByLabelText(field)).toBeInvalid())
  expect(state.sent).toEqual([])
})

test("saving twice quickly adds one Account", async () => {
  const { user, state } = openAccounts()

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await fillIn(user, { name: "Wallet", type: "Cash", amount: "5" })
  await user.dblClick(button("Save"))

  await row("Wallet")
  expect(state.sent).toHaveLength(1)
})

test("the API's refusal is shown in the form, which keeps what was typed", async () => {
  const { user } = openAccounts(everyday)
  api.use(
    http.post("/api/accounts", () =>
      errorReply(
        409,
        "account_name_taken",
        "You already have an Account with this name.",
      ),
    ),
  )

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await fillIn(user, { name: "everyday", type: "Cash", amount: "5" })
  await user.click(button("Save"))

  const dialog = within(screen.getByRole("dialog"))
  expect(
    await dialog.findByText("You already have an Account with this name."),
  ).toBeInTheDocument()
  expect(screen.getByLabelText("Name")).toHaveValue("everyday")
})

test("marks the field that the API's error names", async () => {
  const { user } = openAccounts()
  api.use(
    http.post("/api/accounts", () =>
      errorReply(422, "invalid_input", "Some fields need fixing.", [
        "opening_balance",
      ]),
    ),
  )

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await fillIn(user, { name: "Wallet", type: "Cash", amount: "5" })
  await user.click(button("Save"))

  expect(
    await screen.findByText("Some fields need fixing."),
  ).toBeInTheDocument()
  expect(screen.getByLabelText("Amount")).toBeInvalid()
  expect(screen.getByLabelText("Name")).toBeValid()
})

test("edits an Account, starting from what it has now", async () => {
  const { user, state } = openAccounts(everyday, visa)

  await user.click(await screen.findByRole("button", { name: "Edit Visa" }))
  expect(screen.getByLabelText("Name")).toHaveValue("Visa")
  expect(screen.getByLabelText("Type")).toHaveDisplayValue("Credit card")
  expect(screen.getByLabelText("I owe this")).toBeChecked()
  expect(screen.getByLabelText("Amount")).toHaveValue("300.00")
  await fillIn(user, { name: "Mastercard", owed: false, amount: "20.50" })
  await user.click(button("Save"))

  expect(
    within(await row("Mastercard")).getByText("LKR 20.50"),
  ).toBeInTheDocument()
  expect(screen.queryByText("Visa")).not.toBeInTheDocument()
  expect(state.sent).toEqual([
    { name: "Mastercard", type: "credit_card", opening_balance: "20.50" },
  ])
})

test("Escape closes the form without saving, and returns to the button", async () => {
  const { user, state } = openAccounts(everyday)
  const edit = await screen.findByRole("button", { name: "Edit Everyday" })

  await user.click(edit)
  await fillIn(user, { name: "Changed" })
  await user.keyboard("{Escape}")

  await waitFor(() =>
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument(),
  )
  await waitFor(() => expect(edit).toHaveFocus())
  expect(state.sent).toEqual([])

  await user.click(edit)
  expect(screen.getByLabelText("Name")).toHaveValue("Everyday")
})

test("a click beside the form keeps what was typed", async () => {
  const { user } = openAccounts()

  await user.click(await screen.findByRole("button", { name: "Add Account" }))
  await fillIn(user, { name: "Wallet" })
  await user.click(document.querySelector("[data-slot=dialog-overlay]")!)

  expect(screen.getByLabelText("Name")).toHaveValue("Wallet")
})

test("the form stays open while saving, so a failure is seen", async () => {
  const { user } = openAccounts(everyday)
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  api.use(
    http.patch("/api/accounts/:id", async () => {
      await waiting
      return errorReply(
        500,
        "internal_error",
        "Something went wrong on our side.",
      )
    }),
  )

  await user.click(await screen.findByRole("button", { name: "Edit Everyday" }))
  await user.click(button("Save"))
  await waitFor(() => expect(button("Save")).toBeDisabled())
  await user.keyboard("{Escape}")
  answer()

  expect(await screen.findByText(/request-77/)).toBeInTheDocument()
})

test("archived Accounts are hidden unless Show archived is chosen", async () => {
  const { user } = openAccounts(everyday, oldSavings)
  await row("Everyday")
  expect(screen.queryByText("Old savings")).not.toBeInTheDocument()

  await user.click(screen.getByLabelText("Show archived"))
  expect(within(await row("Old savings")).getByText("Archived")).toBeVisible()

  await user.click(screen.getByLabelText("Show archived"))
  expect(screen.queryByText("Old savings")).not.toBeInTheDocument()
})

test("archives an Account and restores it", async () => {
  const { user, state } = openAccounts(everyday)

  await user.click(
    await screen.findByRole("button", { name: "Archive Everyday" }),
  )
  expect(
    await screen.findByText("All your Accounts are archived."),
  ).toBeVisible()
  expect(screen.queryByText("Everyday")).not.toBeInTheDocument()

  await user.click(screen.getByLabelText("Show archived"))
  await user.click(
    await screen.findByRole("button", { name: "Restore Everyday" }),
  )
  expect(
    await screen.findByRole("button", { name: "Archive Everyday" }),
  ).toBeVisible()
  expect(state.sent).toEqual([{ archived: true }, { archived: false }])
})

test("a failed archiving says so, and the Account stays", async () => {
  const { user } = openAccounts(everyday)
  api.use(http.patch("/api/accounts/:id", () => HttpResponse.error()))

  await user.click(
    await screen.findByRole("button", { name: "Archive Everyday" }),
  )

  expect(await screen.findByText(/can't be reached/)).toBeVisible()
  expect(screen.getByText("Everyday")).toBeVisible()
})

test("deletes an Account only after asking", async () => {
  const { user, state } = openAccounts(everyday, visa)
  const remove = await screen.findByRole("button", { name: "Delete Visa" })

  await user.click(remove)
  const question = screen.getByRole("alertdialog", { name: "Delete Visa?" })
  await user.click(within(question).getByRole("button", { name: "Cancel" }))
  await waitFor(() => expect(question).not.toBeInTheDocument())
  expect(state.accounts).toHaveLength(2)

  await user.click(remove)
  await user.click(button("Delete"))

  await waitFor(() => expect(screen.queryByText("Visa")).toBeNull())
  expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument()
  expect(state.accounts).toEqual([everyday])
})

/** The API's answer when the Account to delete has Transactions. */
function refuseToDelete() {
  api.use(
    http.delete("/api/accounts/:id", () =>
      errorReply(
        409,
        "account_has_transactions",
        "This Account has Transactions. Archive it, or delete them first.",
      ),
    ),
  )
}

test("an Account with Transactions can't be deleted, and can be archived instead", async () => {
  const { user, state } = openAccounts(everyday, visa)
  refuseToDelete()

  await user.click(await screen.findByRole("button", { name: "Delete Visa" }))
  expect(screen.queryByRole("button", { name: "Archive instead" })).toBeNull()
  await user.click(button("Delete"))
  expect(
    await screen.findByText(/This Account has Transactions/),
  ).toBeInTheDocument()
  expect(screen.queryByRole("button", { name: "Delete" })).toBeNull()
  // Archiving can be undone, so the warning about deleting would be wrong beside its button.
  expect(screen.queryByText("This can't be undone.")).toBeNull()
  await user.click(button("Archive instead"))

  await waitFor(() => expect(screen.queryByText("Visa")).toBeNull())
  expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument()
  expect(state.sent).toEqual([{ archived: true }])
})

test("an archived Account with Transactions isn't offered archiving again", async () => {
  const { user } = openAccounts(oldSavings)
  refuseToDelete()

  await user.click(await screen.findByLabelText("Show archived"))
  await user.click(button("Delete Old savings"))
  await user.click(button("Delete"))

  expect(await screen.findByText(/already archived/)).toBeInTheDocument()
  expect(screen.queryByRole("button", { name: "Archive instead" })).toBeNull()
})

test("the question stays open while deleting, so a refusal is seen", async () => {
  const { user } = openAccounts(everyday)
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  api.use(
    http.delete("/api/accounts/:id", async () => {
      await waiting
      return HttpResponse.error()
    }),
  )

  await user.click(
    await screen.findByRole("button", { name: "Delete Everyday" }),
  )
  await user.click(button("Delete"))
  await waitFor(() => expect(button("Delete")).toBeDisabled())
  await user.keyboard("{Escape}")
  answer()

  expect(await screen.findByText(/can't be reached/)).toBeInTheDocument()
})

test("another failure while deleting can be tried again", async () => {
  const { user, state } = openAccounts(everyday)
  api.use(
    http.delete("/api/accounts/:id", () => HttpResponse.error(), {
      once: true,
    }),
  )

  await user.click(
    await screen.findByRole("button", { name: "Delete Everyday" }),
  )
  await user.click(button("Delete"))
  expect(await screen.findByText(/can't be reached/)).toBeInTheDocument()
  await user.click(button("Delete"))

  await waitFor(() => expect(state.accounts).toEqual([]))
})
