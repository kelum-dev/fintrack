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
import { groceries, standInForCategories } from "@/testing/categories"
import { ana, errorReply, standInForLogin } from "@/testing/login"
import {
  pay,
  standInForTransactions,
  transferIn,
  transferOut,
} from "@/testing/transactions"
import { standInForTransfers } from "@/testing/transfers"

/** Opens Transactions for Ana, whose base currency is LKR. */
function open(
  transactions: TransactionReply[] = [transferOut, transferIn],
  accounts: AccountReply[] = [everyday, visa, oldSavings],
) {
  standInForLogin(ana)
  standInForCategories(groceries)
  const state = standInForTransactions(...transactions)
  return {
    accounts: standInForAccounts(...accounts),
    state,
    transfers: standInForTransfers(state),
    ...openApp("/transactions"),
  }
}

afterEach(() => vi.useRealTimers())

const button = (name: string) => screen.getByRole("button", { name })

/** A field of the open form. */
const field = (label: string) =>
  within(screen.getByRole("dialog")).getByLabelText(label)

const choices = (label: string) =>
  within(field(label))
    .getAllByRole("option")
    .map((option) => option.textContent)

const dialogCloses = () =>
  waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())

/** The Account and amount of every Transaction in the list. */
const rows = () =>
  screen
    .getAllByRole("listitem")
    .map((item) => [
      within(item).getByText(/^(Everyday|Visa|Old savings)$/).textContent,
      within(item).getByText(/LKR/).textContent,
    ])

type Typed = {
  from?: string
  to?: string
  amount?: string
  date?: string
  note?: string
}

async function fillIn(user: UserEvent, typed: Typed) {
  if (typed.from) await user.selectOptions(field("From"), typed.from)
  if (typed.to) await user.selectOptions(field("To"), typed.to)
  for (const [label, text] of [
    ["Amount", typed.amount],
    ["Date", typed.date],
    ["Note (optional)", typed.note],
  ] as const) {
    if (text === undefined) continue
    await user.clear(field(label))
    if (text) await user.type(field(label), text)
  }
}

/** Everything that a new Transfer must have. */
const payVisa: Typed = {
  from: "Everyday",
  to: "Visa",
  amount: "50.00",
  date: "2026-11-03",
}
const payVisaSent = {
  from_account_id: everyday.id,
  to_account_id: visa.id,
  date: "2026-11-03",
  amount: "50.00",
  note: null,
}

/** Opens the form for a new Transfer once the page has loaded. */
async function openForm(user: UserEvent) {
  await waitFor(() => expect(button("Add Transfer")).toBeEnabled())
  await user.click(button("Add Transfer"))
}

const EVERYDAY_ROW = "Transfer, Everyday, 2 Jan 2027"
const VISA_ROW = "Transfer, Visa, 2 Jan 2027"

/** Opens the form for the Transfer with this row, and waits until its details have arrived. */
async function openEdit(user: UserEvent, row = EVERYDAY_ROW) {
  await user.click(await screen.findByRole("button", { name: `Edit ${row}` }))
  await within(screen.getByRole("dialog")).findByLabelText("From")
}

test("adds a Transfer once, and both its rows appear", async () => {
  const { user, transfers } = open([])

  await openForm(user)
  await fillIn(user, { ...payVisa, amount: "1,250.00", note: " Card bill " })
  await user.click(button("Save"))
  await dialogCloses()

  expect(rows()).toEqual([
    ["Visa", "LKR 1,250.00"],
    ["Everyday", "-LKR 1,250.00"],
  ])
  expect(transfers.sent).toEqual([
    { ...payVisaSent, amount: "1250.00", note: "Card bill" },
  ])
})

test("a new Transfer starts with today's date, and needs no note", async () => {
  vi.useFakeTimers({ now: new Date(2026, 10, 3, 9), toFake: ["Date"] })
  const { user, transfers } = open([])

  await openForm(user)
  expect(field("Date")).toHaveValue("2026-11-03")
  await fillIn(user, { from: "Everyday", to: "Visa", amount: "50.00" })
  await user.click(button("Save"))

  await waitFor(() => expect(transfers.sent).toEqual([payVisaSent]))
})

test("a new Transfer can't use an archived Account", async () => {
  const { user } = open([])

  await openForm(user)

  const offered = ["Choose an Account", "Everyday", "Visa"]
  expect(choices("From")).toEqual(offered)
  expect(choices("To")).toEqual(offered)
})

test("with a single Account in use, the page says that a Transfer needs two", async () => {
  const { user, address } = open([pay], [everyday, oldSavings])

  expect(await screen.findByText(/A Transfer needs two Accounts/)).toBeVisible()
  expect(button("Add Transfer")).toBeDisabled()
  expect(button("Add Transaction")).toBeEnabled()
  await user.click(screen.getByRole("link", { name: "Go to Accounts" }))

  expect(address()).toBe("/accounts")
})

test("an empty form says what each field needs, and sends nothing", async () => {
  const { user, transfers } = open([])

  await openForm(user)
  await user.clear(field("Date"))
  await user.click(button("Save"))

  await waitFor(() => expect(field("From")).toBeInvalid())
  for (const [label, message] of [
    ["From", "Choose an Account."],
    ["To", "Choose an Account."],
    ["Amount", "Enter an amount such as 1,250.00, without a minus sign."],
    ["Date", "Enter a date."],
  ] as const) {
    expect(field(label)).toHaveAccessibleDescription(message)
  }
  expect(field("Note (optional)")).toBeValid()
  expect(transfers.sent).toEqual([])
})

test.each<[string, Typed, string, string]>([
  ["a minus sign", { amount: "-50" }, "Amount", "without a minus sign"],
  ["an amount of zero", { amount: "0.00" }, "Amount", "can't be zero"],
  ["a future date", { date: "2999-01-01" }, "Date", "can't be in the future"],
])("%s is refused before sending", async (_case, details, label, message) => {
  const { user, transfers } = open([])

  await openForm(user)
  await fillIn(user, { ...payVisa, ...details })
  await user.click(button("Save"))

  await waitFor(() =>
    expect(field(label)).toHaveAccessibleDescription(
      expect.stringContaining(message),
    ),
  )
  expect(transfers.sent).toEqual([])
})

test("a note takes at most 1000 characters", async () => {
  const { user, transfers } = open([])

  await openForm(user)
  await fillIn(user, payVisa)
  await user.click(field("Note (optional)"))
  await user.paste("a".repeat(1001))
  await user.click(button("Save"))

  await waitFor(() =>
    expect(field("Note (optional)")).toHaveAccessibleDescription(
      "Use at most 1000 characters.",
    ),
  )
  expect(transfers.sent).toEqual([])
})

test("the two Accounts must differ, and changing either one settles it", async () => {
  const { user, transfers } = open([])

  await openForm(user)
  await fillIn(user, { ...payVisa, from: "Visa" })
  await user.click(button("Save"))
  await waitFor(() =>
    expect(field("To")).toHaveAccessibleDescription(
      "Choose a different Account.",
    ),
  )
  expect(transfers.sent).toEqual([])

  await fillIn(user, { from: "Everyday" })
  await waitFor(() => expect(field("To")).toBeValid())
  await user.click(button("Save"))
  await waitFor(() => expect(transfers.sent).toEqual([payVisaSent]))
})

test("the API's refusal is shown in the form, with the field it names", async () => {
  const { user } = open([])
  const message = "This Account is archived."
  api.use(
    http.post("/api/transfers", () =>
      errorReply(409, "account_archived", message, ["to_account_id"]),
    ),
  )

  await openForm(user)
  await fillIn(user, payVisa)
  await user.click(button("Save"))

  const dialog = within(screen.getByRole("dialog"))
  expect(await dialog.findByText(message)).toBeInTheDocument()
  expect(field("To")).toBeInvalid()
  expect(field("From")).toBeValid()
  expect(field("Amount")).toHaveValue("50.00")
})

test.each([EVERYDAY_ROW, VISA_ROW])(
  "editing the row %s changes the whole Transfer",
  async (row) => {
    const note = "Card bill"
    const { user, transfers } = open([
      { ...transferOut, note },
      { ...transferIn, note },
    ])

    await openEdit(user, row)
    expect(field("From")).toHaveDisplayValue("Everyday")
    expect(field("To")).toHaveDisplayValue("Visa")
    expect(field("Amount")).toHaveValue("50.00")
    expect(field("Date")).toHaveValue("2027-01-02")
    expect(field("Note (optional)")).toHaveValue("Card bill")
    await fillIn(user, { from: "Visa", to: "Everyday", amount: "20.5" })
    await fillIn(user, { date: "2026-11-03", note: "" })
    await user.click(button("Save"))
    await dialogCloses()

    expect(rows()).toEqual([
      ["Everyday", "LKR 20.50"],
      ["Visa", "-LKR 20.50"],
    ])
    // Null removes the note. The API refuses an empty text.
    expect(transfers.sent).toEqual([
      {
        from_account_id: visa.id,
        to_account_id: everyday.id,
        date: "2026-11-03",
        amount: "20.5",
        note: null,
      },
    ])
  },
)

test("a Transfer of an archived Account can be corrected and stays there", async () => {
  const { user, transfers } = open([
    transferOut,
    { ...transferIn, account_id: oldSavings.id },
  ])

  await openEdit(user)
  expect(choices("From")).toEqual(["Everyday", "Visa", "Old savings"])
  expect(field("To")).toHaveDisplayValue("Old savings")
  await fillIn(user, { amount: "60" })
  await user.click(button("Save"))

  await waitFor(() =>
    expect(transfers.sent).toEqual([
      expect.objectContaining({ to_account_id: oldSavings.id, amount: "60" }),
    ]),
  )
})

test("the form waits for the Transfer, and then the keyboard is in its first field", async () => {
  const { user } = open()
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  api.use(
    http.get("/api/transfers/:id", async () => {
      await waiting
    }),
  )

  await user.click(
    await screen.findByRole("button", { name: `Edit ${EVERYDAY_ROW}` }),
  )
  const dialog = within(screen.getByRole("dialog", { name: "Edit Transfer" }))
  expect(dialog.getByRole("status")).toHaveTextContent("Loading…")
  expect(dialog.queryByRole("button", { name: "Save" })).toBeNull()
  answer()

  await waitFor(() => expect(field("From")).toHaveFocus())
  expect(dialog.queryByRole("status")).toBeNull()
  expect(button("Save")).toBeEnabled()
})

test("when the Transfer can't be read, the dialog says so and can try again", async () => {
  const { user } = open()
  api.use(
    http.get(
      "/api/transfers/:id",
      () => errorReply(500, "internal_error", "Something went wrong."),
      { once: true },
    ),
  )

  await user.click(
    await screen.findByRole("button", { name: `Edit ${EVERYDAY_ROW}` }),
  )
  const dialog = within(screen.getByRole("dialog"))
  expect(await dialog.findByText(/request-77/)).toBeInTheDocument()
  expect(dialog.queryByLabelText("From")).toBeNull()
  await user.click(dialog.getByRole("button", { name: "Try again" }))

  expect(await dialog.findByLabelText("From")).toHaveDisplayValue("Everyday")
  expect(dialog.queryByText(/request-77/)).toBeNull()
})

test("the form always starts from what the Transfer has now", async () => {
  const { user, state } = open()
  await openEdit(user)
  await user.click(button("Cancel"))
  await dialogCloses()

  // Changed somewhere else, such as in another tab.
  state.transactions = [
    { ...transferOut, amount: "-75.00" },
    { ...transferIn, amount: "75.00" },
  ]
  await openEdit(user)

  expect(field("Amount")).toHaveValue("75.00")
})

test("returning to the browser tab keeps what was typed", async () => {
  const { user, state } = open()
  await openEdit(user)
  await fillIn(user, { amount: "60" })

  state.transactions = [
    { ...transferOut, amount: "-75.00" },
    { ...transferIn, amount: "75.00" },
  ]
  document.dispatchEvent(new Event("visibilitychange", { bubbles: true }))
  // Time for an answer to arrive, if one was asked for.
  await delay(50)

  expect(field("Amount")).toHaveValue("60")
})

test.each([
  [EVERYDAY_ROW, "-LKR 50.00"],
  [VISA_ROW, "LKR 50.00"],
])("deleting the row %s deletes both, after asking", async (row) => {
  const { user, state } = open([transferOut, transferIn, pay])
  const remove = await screen.findByRole("button", { name: `Delete ${row}` })

  await user.click(remove)
  const question = screen.getByRole("alertdialog", {
    name: "Delete this Transfer?",
  })
  expect(question).toHaveTextContent(
    "LKR 50.00 on 2 Jan 2027. Both of its rows will be deleted, one in each Account. This can't be undone.",
  )
  expect(question).not.toHaveTextContent("-LKR")
  await user.click(within(question).getByRole("button", { name: "Cancel" }))
  await waitFor(() => expect(question).not.toBeInTheDocument())
  expect(state.transactions).toHaveLength(3)

  await user.click(remove)
  await user.click(button("Delete"))

  await waitFor(() => expect(rows()).toEqual([["Everyday", "LKR 1,250.00"]]))
  expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument()
  expect(state.transactions).toEqual([pay])
})

test("a failed delete says so in the question", async () => {
  const { user } = open()
  api.use(http.delete("/api/transfers/:id", () => HttpResponse.error()))

  await user.click(
    await screen.findByRole("button", { name: `Delete ${VISA_ROW}` }),
  )
  await user.click(button("Delete"))

  const question = within(screen.getByRole("alertdialog"))
  expect(await question.findByText(/can't be reached/)).toBeInTheDocument()
})

test.each<[string, (user: UserEvent) => Promise<void>]>([
  [
    "adding",
    async (user) => {
      await openForm(user)
      await fillIn(user, payVisa)
      await user.click(button("Save"))
    },
  ],
  [
    "editing",
    async (user) => {
      await openEdit(user)
      await fillIn(user, { amount: "60" })
      await user.click(button("Save"))
    },
  ],
  [
    "deleting",
    async (user) => {
      await user.click(
        await screen.findByRole("button", { name: `Delete ${VISA_ROW}` }),
      )
      await user.click(button("Delete"))
    },
  ],
])(
  "after %s a Transfer, both Accounts have their new balances at once",
  async (_change, makeChange) => {
    const { user, accounts, goTo } = open()
    await screen.findByRole("button", { name: `Edit ${VISA_ROW}` })
    // The API calculates balances. This is what it answers from now on.
    accounts.accounts = [
      { ...everyday, balance: "1111.00" },
      { ...visa, balance: "-222.00" },
    ]

    await makeChange(user)
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).toBeNull()
      expect(screen.queryByRole("alertdialog")).toBeNull()
    })
    // No further answer, so what appears is what the change itself fetched.
    api.use(http.get("/api/accounts", () => delay("infinite")))
    await goTo("/accounts")

    expect(screen.getByText("LKR 1,111.00")).toBeVisible()
    expect(screen.getByText("-LKR 222.00")).toBeVisible()
  },
)
