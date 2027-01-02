import { screen, waitFor, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { delay, http, HttpResponse } from "msw"
import { afterEach, expect, test, vi } from "vitest"

import type { AccountReply, TransactionReply } from "@/api/generated"
import {
  everyday,
  oldSavings,
  standInForAccounts,
  visa,
} from "@/testing/accounts"
import { api } from "@/testing/api"
import { openApp } from "@/testing/app"
import {
  food,
  groceries,
  salary,
  standInForCategories,
} from "@/testing/categories"
import { ana, errorReply, standInForLogin } from "@/testing/login"
import {
  busRides,
  oldFee,
  pay,
  shopping,
  standInForTransactions,
  transferIn,
  transferOut,
} from "@/testing/transactions"

/** Prepares everything the page reads, for Ana, whose base currency is LKR. */
function prepare(
  transactions: TransactionReply[],
  accounts: AccountReply[] = [everyday, visa, oldSavings],
) {
  standInForLogin(ana)
  standInForCategories(food, groceries, salary)
  return {
    accounts: standInForAccounts(...accounts),
    state: standInForTransactions(...transactions),
  }
}

function openTransactions(...transactions: TransactionReply[]) {
  return { ...prepare(transactions), ...openApp("/transactions") }
}

afterEach(() => vi.useRealTimers())

const button = (name: string) => screen.getByRole("button", { name })

/** The list item of one Transaction. */
async function row(description: string) {
  const item = (await screen.findByText(description)).closest("li")
  expect(item).not.toBeNull()
  return item!
}

type Typed = {
  moneyIn?: boolean
  amount?: string
  date?: string
  description?: string
  merchant?: string
  account?: string
  category?: string
  note?: string
}

async function fillIn(user: UserEvent, typed: Typed) {
  const { moneyIn, account, category, ...texts } = typed
  if (moneyIn !== undefined) {
    await user.click(screen.getByLabelText(moneyIn ? "Money in" : "Money out"))
  }
  for (const [label, text] of [
    ["Amount", texts.amount],
    ["Date", texts.date],
    ["Description", texts.description],
    ["Merchant (optional)", texts.merchant],
    ["Note (optional)", texts.note],
  ] as const) {
    if (text === undefined) continue
    await user.clear(screen.getByLabelText(label))
    if (text) await user.type(screen.getByLabelText(label), text)
  }
  if (account) {
    await user.selectOptions(screen.getByLabelText("Account"), account)
  }
  if (category) {
    await user.selectOptions(screen.getByLabelText("Category"), category)
  }
}

/** Everything that a new Transaction must have. */
const coffee: Typed = {
  amount: "4.00",
  date: "2026-11-03",
  description: "Coffee",
  account: "Everyday",
}
const coffeeSent = {
  account_id: everyday.id,
  date: "2026-11-03",
  amount: "-4.00",
  description: "Coffee",
  merchant: null,
  category_id: null,
  note: null,
}

/** Opens the form for a new Transaction once the page has loaded. */
async function openForm(user: UserEvent) {
  await waitFor(() => expect(button("Add Transaction")).toBeEnabled())
  await user.click(button("Add Transaction"))
}

const choices = (label: string) =>
  within(screen.getByLabelText(label))
    .getAllByRole("option")
    .map((option) => option.textContent)

const descriptions = () =>
  within(screen.getByRole("list", { name: "Transactions" }))
    .getAllByRole("listitem")
    .map((item) => within(item).getByText(/^(Bus|[A-Z]{4,})/).textContent)

test("the menu leads to Transactions", async () => {
  prepare([pay])
  const { user } = openApp("/accounts")

  await user.click(await screen.findByRole("link", { name: "Transactions" }))

  expect(
    await screen.findByRole("heading", { name: "Transactions" }),
  ).toBeVisible()
})

test("shows each Transaction's details, newest first", async () => {
  openTransactions(oldFee, pay, shopping)

  const newest = within(await row("KEELLS 0042"))
  expect(newest.getByText("1 Jan 2027")).toBeVisible()
  expect(newest.getByText("Keells")).toBeVisible()
  expect(newest.getByText("Visa")).toBeVisible()
  expect(newest.getByText("Groceries")).toBeVisible()
  expect(newest.getByText("-LKR 4.00")).toBeVisible()
  expect(
    within(await row("ACME PAYROLL")).getByText("LKR 1,250.00"),
  ).toBeVisible()
  // Its Account is archived, and its name is still shown.
  const oldest = within(await row("MONTHLY FEE"))
  expect(oldest.getByText("Old savings")).toBeVisible()
  expect(oldest.getByText("No Category")).toBeVisible()

  expect(descriptions()).toEqual(["KEELLS 0042", "ACME PAYROLL", "MONTHLY FEE"])
  expect(screen.getByText("3 Transactions")).toBeVisible()
  expect(screen.queryByRole("navigation", { name: "Pages" })).toBeNull()
})

test("the two rows of a Transfer say so, and can't be changed alone", async () => {
  openTransactions(transferOut, transferIn, pay)
  await row("ACME PAYROLL")

  const names = screen
    .getAllByRole("button", { name: /^(Edit|Delete) / })
    .map((found) => found.getAttribute("aria-label"))
  expect(names).toEqual([
    "Edit ACME PAYROLL, 31 Dec 2026",
    "Delete ACME PAYROLL, 31 Dec 2026",
  ])
  expect(screen.queryByText("No Category")).not.toBeInTheDocument()
})

test("shows 50 to a page, with page numbers and the total count", async () => {
  const { user, address } = openTransactions(...busRides(120))
  await row("Bus 120")
  expect(descriptions()).toHaveLength(50)
  expect(screen.getByText("120 Transactions")).toBeVisible()
  const pages = within(screen.getByRole("navigation", { name: "Pages" }))
  expect(pages.getAllByRole("link").map((link) => link.textContent)).toEqual([
    "1",
    "2",
    "3",
  ])
  expect(pages.getByRole("link", { current: "page" })).toHaveTextContent("1")

  await user.click(pages.getByRole("link", { name: "Page 3" }))

  await row("Bus 20")
  expect(descriptions()).toHaveLength(20)
  expect(pages.getByRole("link", { current: "page" })).toHaveTextContent("3")
  expect(address()).toBe("/transactions?page=3")
})

test("the old page stays, marked as loading, until the next one arrives", async () => {
  const { user } = openTransactions(...busRides(60))
  await row("Bus 60")
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  api.use(
    http.get("/api/transactions", async () => {
      await waiting
    }),
  )

  const second = screen.getByRole("link", { name: "Page 2" })
  await user.click(second)
  expect(screen.getByRole("status")).toHaveTextContent("Loading…")
  expect(screen.getByText("Bus 60")).toBeInTheDocument()
  expect(second).toHaveFocus()
  answer()

  await row("Bus 10")
  expect(screen.queryByText("Bus 60")).not.toBeInTheDocument()
  expect(screen.getByRole("status")).toHaveTextContent("60 Transactions")
  expect(second).toHaveFocus()
})

test("a page past the end leads to the last one", async () => {
  prepare(busRides(60))
  const { address } = openApp("/transactions?page=9")

  await row("Bus 10")
  expect(address()).toBe("/transactions?page=2")
})

test.each(["banana", "0", "-1", "1.5", ""])(
  "a page called %j is the first one",
  async (page) => {
    prepare(busRides(60))
    openApp(`/transactions?page=${page}`)

    expect(await row("Bus 60")).toBeVisible()
  },
)

test("says it is loading, and only then that there are no Transactions", async () => {
  prepare([])
  api.use(
    http.get("/api/transactions", async () => {
      await delay(50)
      return HttpResponse.json({ items: [], total: 0, page: 1, page_size: 50 })
    }),
  )
  openApp("/transactions")
  await screen.findByRole("heading", { name: "Transactions" })

  expect(screen.getByRole("status")).toHaveTextContent("Loading…")
  expect(screen.queryByText(/no Transactions yet/)).not.toBeInTheDocument()
  expect(await screen.findByText(/no Transactions yet/)).toBeVisible()
  expect(button("Add Transaction")).toBeEnabled()
})

test.each(["accounts", "categories"])(
  "says it is loading until the %s have arrived too",
  async (list) => {
    prepare([pay])
    let answer = () => {}
    const waiting = new Promise<void>((resolve) => (answer = resolve))
    let asked = false
    api.use(
      http.get("/api/transactions", () => {
        asked = true
      }),
      http.get(`/api/${list}`, async () => {
        await waiting
      }),
    )
    openApp("/transactions")
    await waitFor(() => expect(asked).toBe(true))
    // Time for the Transactions to arrive, which alone aren't enough to show a row.
    await delay(50)

    expect(screen.getByRole("status")).toHaveTextContent("Loading…")
    answer()
    expect(await row("ACME PAYROLL")).toBeVisible()
  },
)

test.each(["transactions", "accounts", "categories"])(
  "when the %s can't be read, the page says so and can try again",
  async (list) => {
    prepare([pay])
    api.use(
      http.get(
        `/api/${list}`,
        () =>
          errorReply(
            500,
            "internal_error",
            "Something went wrong on our side.",
          ),
        { once: true },
      ),
    )
    const { user } = openApp("/transactions")
    expect(await screen.findByText(/request-77/)).toBeVisible()
    expect(screen.queryByText(/no Transactions yet/)).not.toBeInTheDocument()
    expect(screen.queryByText("ACME PAYROLL")).not.toBeInTheDocument()

    await user.click(button("Try again"))

    expect(await row("ACME PAYROLL")).toBeVisible()
    await waitFor(() => expect(screen.queryByText(/request-77/)).toBeNull())
  },
)

test.each([
  ["no Accounts", []],
  ["only archived Accounts", [oldSavings]],
])("with %s, it leads to Accounts first", async (_case, accounts) => {
  prepare([], accounts)
  const { user, address } = openApp("/transactions")

  expect(await screen.findByText(/needs an Account/)).toBeVisible()
  await user.click(await screen.findByRole("link", { name: "Go to Accounts" }))

  expect(address()).toBe("/accounts")
})

test("without an Account to add to, no Transaction can be added", async () => {
  prepare([oldFee], [oldSavings])
  openApp("/transactions")

  await row("MONTHLY FEE")
  expect(button("Add Transaction")).toBeDisabled()
})

test("adds a Transaction, as money out unless Money in is chosen", async () => {
  const { user, state } = openTransactions(pay)

  await openForm(user)
  expect(screen.getByLabelText("Money out")).toBeChecked()
  await fillIn(user, {
    ...coffee,
    amount: "1,250.00",
    description: " Coffee machine ",
    merchant: " Keells ",
    category: "Food / Groceries",
    note: "For the office",
  })
  await user.click(button("Save"))

  const added = within(await row("Coffee machine"))
  expect(added.getByText("-LKR 1,250.00")).toBeInTheDocument()
  expect(added.getByText("3 Nov 2026")).toBeInTheDocument()
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  expect(state.sent).toEqual([
    {
      account_id: everyday.id,
      date: "2026-11-03",
      amount: "-1250.00",
      description: "Coffee machine",
      merchant: "Keells",
      category_id: groceries.id,
      note: "For the office",
    },
  ])
})

test("adds money in, leaving out what is optional", async () => {
  const { user, state } = openTransactions()

  await openForm(user)
  await fillIn(user, { ...coffee, moneyIn: true, merchant: "  " })
  await user.click(button("Save"))

  expect(within(await row("Coffee")).getByText("LKR 4.00")).toBeInTheDocument()
  expect(state.sent).toEqual([{ ...coffeeSent, amount: "4.00" }])
})

test("a new Transaction starts with today's date", async () => {
  vi.useFakeTimers({ now: new Date(2026, 10, 3, 9), toFake: ["Date"] })
  const { user } = openTransactions()

  await openForm(user)

  expect(screen.getByLabelText("Date")).toHaveValue("2026-11-03")
})

test("offers every Category, and only Accounts that aren't archived", async () => {
  const { user } = openTransactions()

  await openForm(user)

  expect(choices("Account")).toEqual(["Choose an Account", "Everyday", "Visa"])
  // Money in under a spending Category is a Refund, so the direction doesn't limit the choice.
  expect(choices("Category")).toEqual([
    "No Category",
    "Food",
    "Food / Groceries",
    "Salary",
  ])
})

test("an empty form says what each field needs, and sends nothing", async () => {
  const { user, state } = openTransactions()

  await openForm(user)
  await user.clear(screen.getByLabelText("Date"))
  await user.click(button("Save"))

  await screen.findByText("Choose an Account.")
  for (const [label, message] of [
    ["Amount", "Enter an amount such as 1,250.00, without a minus sign."],
    ["Date", "Enter a date."],
    ["Description", "Enter a description."],
    ["Account", "Choose an Account."],
  ] as const) {
    expect(screen.getByLabelText(label)).toHaveAccessibleDescription(message)
  }
  expect(screen.getByLabelText("Merchant (optional)")).toBeValid()
  expect(screen.getByLabelText("Category")).toBeValid()
  expect(screen.getByLabelText("Note (optional)")).toBeValid()
  expect(state.sent).toEqual([])
})

test.each<[string, Typed, string]>([
  ["1,25", { amount: "1,25" }, "Amount"],
  ["a minus sign", { amount: "-4.00" }, "Amount"],
  ["an amount of zero", { amount: "0.00" }, "Amount"],
  ["a year of two digits", { date: "0026-11-03" }, "Date"],
  ["a description of spaces", { description: "  " }, "Description"],
])("%s is refused before sending", async (_case, details, field) => {
  const { user, state } = openTransactions()

  await openForm(user)
  await fillIn(user, { ...coffee, ...details })
  await user.click(button("Save"))

  await waitFor(() => expect(screen.getByLabelText(field)).toBeInvalid())
  expect(state.sent).toEqual([])
})

test.each([
  ["Description", 500],
  ["Merchant (optional)", 100],
  ["Note (optional)", 1000],
])("%s takes at most %i characters", async (label, limit) => {
  const { user, state } = openTransactions()

  await openForm(user)
  await fillIn(user, coffee)
  await user.clear(screen.getByLabelText(label))
  await user.click(screen.getByLabelText(label))
  await user.paste("a".repeat(limit + 1))
  await user.click(button("Save"))

  await waitFor(() =>
    expect(screen.getByLabelText(label)).toHaveAccessibleDescription(
      `Use at most ${limit} characters.`,
    ),
  )
  expect(state.sent).toEqual([])

  await user.click(screen.getByLabelText(label))
  await user.keyboard("{End}{Backspace}")
  await user.click(button("Save"))
  await waitFor(() => expect(state.sent).toHaveLength(1))
})

test("a date after today is refused, and today is not", async () => {
  vi.useFakeTimers({ now: new Date(2026, 10, 3, 9), toFake: ["Date"] })
  const { user, state } = openTransactions()

  await openForm(user)
  await fillIn(user, { ...coffee, date: "2026-11-04" })
  await user.click(button("Save"))
  await waitFor(() =>
    expect(screen.getByLabelText("Date")).toHaveAccessibleDescription(
      "The date can't be in the future.",
    ),
  )
  expect(state.sent).toEqual([])

  await fillIn(user, { date: "2026-11-03" })
  await user.click(button("Save"))
  await waitFor(() => expect(state.sent).toEqual([coffeeSent]))
})

test("the API's refusal is shown in the form, with the field it names", async () => {
  const { user } = openTransactions()
  const message = "The date can't be in the future."
  api.use(
    http.post("/api/transactions", () =>
      errorReply(422, "future_date", message, ["date"]),
    ),
  )

  await openForm(user)
  await fillIn(user, coffee)
  await user.click(button("Save"))

  const dialog = within(screen.getByRole("dialog"))
  expect(await dialog.findByText(message)).toBeInTheDocument()
  expect(screen.getByLabelText("Date")).toBeInvalid()
  expect(screen.getByLabelText("Description")).toHaveValue("Coffee")
})

test("after a change, the Accounts page has the new balance at once", async () => {
  const { user, accounts, goTo } = openTransactions()

  await openForm(user)
  await fillIn(user, coffee)
  // The API calculates balances. This is what it answers once the coffee is stored.
  accounts.accounts = [{ ...everyday, balance: "1246.00" }]
  await user.click(button("Save"))
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
  // No further answer, so what appears is what the change itself fetched.
  api.use(http.get("/api/accounts", () => delay("infinite")))
  await goTo("/accounts")

  expect(screen.getByText("LKR 1,246.00")).toBeVisible()
})

test("edits a Transaction, starting from what it has now", async () => {
  const { user, state } = openTransactions(shopping, pay)

  await user.click(
    await screen.findByRole("button", { name: "Edit KEELLS 0042, 1 Jan 2027" }),
  )
  expect(screen.getByLabelText("Money out")).toBeChecked()
  expect(screen.getByLabelText("Amount")).toHaveValue("4.00")
  expect(screen.getByLabelText("Date")).toHaveValue("2027-01-01")
  expect(screen.getByLabelText("Description")).toHaveValue("KEELLS 0042")
  expect(screen.getByLabelText("Merchant (optional)")).toHaveValue("Keells")
  expect(screen.getByLabelText("Account")).toHaveDisplayValue("Visa")
  expect(screen.getByLabelText("Category")).toHaveDisplayValue(
    "Food / Groceries",
  )
  expect(screen.getByLabelText("Note (optional)")).toHaveValue("Milk and bread")
  await fillIn(user, {
    moneyIn: true,
    amount: "20.5",
    merchant: "",
    category: "No Category",
    note: "",
  })
  await user.click(button("Save"))

  const edited = await row("KEELLS 0042")
  expect(within(edited).getByText("LKR 20.50")).toBeInTheDocument()
  expect(within(edited).getByText("No Category")).toBeInTheDocument()
  // Null removes a detail. The API refuses an empty text.
  expect(state.sent).toEqual([
    {
      account_id: visa.id,
      date: "2027-01-01",
      amount: "20.5",
      description: "KEELLS 0042",
      merchant: null,
      category_id: null,
      note: null,
    },
  ])
})

test("money in is edited as Money in", async () => {
  const { user } = openTransactions(pay)

  await user.click(
    await screen.findByRole("button", {
      name: "Edit ACME PAYROLL, 31 Dec 2026",
    }),
  )

  expect(screen.getByLabelText("Money in")).toBeChecked()
  expect(screen.getByLabelText("Amount")).toHaveValue("1250.00")
})

test("a Transaction in an archived Account can be corrected and stays there", async () => {
  const { user, state } = openTransactions(oldFee)

  await user.click(
    await screen.findByRole("button", {
      name: "Edit MONTHLY FEE, 30 Jun 2026",
    }),
  )
  expect(choices("Account")).toEqual(["Everyday", "Visa", "Old savings"])
  expect(screen.getByLabelText("Account")).toHaveDisplayValue("Old savings")
  await fillIn(user, { description: "Yearly fee" })
  await user.click(button("Save"))

  await row("Yearly fee")
  expect(state.sent).toEqual([
    expect.objectContaining({ account_id: oldSavings.id }),
  ])
})

test("deletes a Transaction only after asking", async () => {
  const { user, state } = openTransactions(shopping, pay)
  const remove = await screen.findByRole("button", {
    name: "Delete KEELLS 0042, 1 Jan 2027",
  })

  await user.click(remove)
  const question = screen.getByRole("alertdialog", {
    name: "Delete this Transaction?",
  })
  expect(question).toHaveTextContent(
    "KEELLS 0042, -LKR 4.00 on 1 Jan 2027. This can't be undone.",
  )
  await user.click(within(question).getByRole("button", { name: "Cancel" }))
  await waitFor(() => expect(question).not.toBeInTheDocument())
  expect(state.transactions).toHaveLength(2)

  await user.click(remove)
  await user.click(button("Delete"))

  await waitFor(() => expect(screen.queryByText("KEELLS 0042")).toBeNull())
  expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument()
  expect(state.transactions).toEqual([pay])
})

test("a failed delete says so in the question", async () => {
  const { user } = openTransactions(pay)
  api.use(http.delete("/api/transactions/:id", () => HttpResponse.error()))

  await user.click(
    await screen.findByRole("button", {
      name: "Delete ACME PAYROLL, 31 Dec 2026",
    }),
  )
  await user.click(button("Delete"))

  const question = within(screen.getByRole("alertdialog"))
  expect(await question.findByText(/can't be reached/)).toBeInTheDocument()
})

test("deleting the only one on the last page leads to the page before", async () => {
  prepare(busRides(51))
  const { user, address } = openApp("/transactions?page=2")

  await user.click(
    await screen.findByRole("button", { name: "Delete Bus 1, 30 Jun 2026" }),
  )
  await user.click(button("Delete"))

  await row("Bus 51")
  expect(address()).toBe("/transactions?page=1")
  expect(screen.queryByText(/no Transactions yet/)).not.toBeInTheDocument()
})
