import { screen, waitFor, within } from "@testing-library/react"
import { http } from "msw"
import { expect, test } from "vitest"

import type { TransactionReply } from "@/api/generated"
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
} from "@/testing/transactions"

/** Opens an address for Ana, who has these Transactions. */
function open(
  address: string,
  transactions: TransactionReply[] = [pay, shopping, oldFee],
) {
  standInForLogin(ana)
  standInForAccounts(everyday, visa, oldSavings)
  standInForCategories(food, groceries, salary)
  standInForTransactions(...transactions)
  return openApp(address)
}

const button = (name: string) => screen.getByRole("button", { name })

/** Waits until the list shows exactly these, in this order. */
const expectList = (...descriptions: string[]) =>
  waitFor(() => {
    const list = screen.getByRole("list", { name: "Transactions" })
    const shown = within(list)
      .getAllByRole("listitem")
      .map((item) => item.querySelector(".font-medium")?.textContent)
    expect(shown).toEqual(descriptions)
  })

const everything = ["KEELLS 0042", "ACME PAYROLL", "MONTHLY FEE"]

test.each([
  ["Date from", "2026-12-31", ["KEELLS 0042", "ACME PAYROLL"], "date_from"],
  ["Date to", "2026-12-31", ["ACME PAYROLL", "MONTHLY FEE"], "date_to"],
  ["Amount from", "-2.50", ["ACME PAYROLL", "MONTHLY FEE"], "amount_min"],
  ["Amount to", "-2.50", ["KEELLS 0042", "MONTHLY FEE"], "amount_max"],
  ["Description or Merchant", "keells", ["KEELLS 0042"], "text"],
])("filters by %s", async (label, typed, found, name) => {
  const { user, address } = open("/transactions")
  await expectList(...everything)

  await user.type(screen.getByLabelText(label), typed)
  await user.click(button("Filter"))

  await expectList(...found)
  expect(address()).toBe(`/transactions?${name}=${typed}`)
})

test.each([
  ["Account", "Old savings", "MONTHLY FEE", `account_id=${oldSavings.id}`],
  [
    "Category",
    "Food / Groceries",
    "KEELLS 0042",
    `category_id=${groceries.id}`,
  ],
])("filters by %s", async (label, choice, found, search) => {
  const { user, address } = open("/transactions")
  await expectList(...everything)

  await user.selectOptions(screen.getByLabelText(label), choice)
  await user.click(button("Filter"))

  await expectList(found)
  expect(address()).toBe(`/transactions?${search}`)
})

test("filters can be combined, and Enter applies them", async () => {
  const { user, address } = open("/transactions")
  await expectList(...everything)

  await user.type(screen.getByLabelText("Amount to"), "0")
  await user.type(screen.getByLabelText("Date from"), "2026-07-01")
  await user.type(
    screen.getByLabelText("Description or Merchant"),
    " e {Enter}",
  )

  await expectList("KEELLS 0042")
  expect(address()).toBe(
    "/transactions?text=e&date_from=2026-07-01&amount_max=0",
  )
})

test("an address with filters opens with them, in the list and in the form", async () => {
  open(
    `/transactions?text=ee&account_id=${visa.id}&category_id=${groceries.id}` +
      "&date_from=2026-01-01&date_to=2027-01-31&amount_min=-1250.00&amount_max=-1",
  )

  await expectList("KEELLS 0042")
  expect(screen.getByText("1 Transaction")).toBeVisible()
  for (const [label, shown] of [
    ["Description or Merchant", "ee"],
    ["Account", "Visa"],
    ["Category", "Food / Groceries"],
    ["Date from", "2026-01-01"],
    ["Date to", "2027-01-31"],
    ["Amount from", "-1250.00"],
    ["Amount to", "-1"],
  ] as const) {
    expect(screen.getByLabelText(label)).toHaveDisplayValue(shown)
  }
})

test("going back undoes the last filter, in the list and in the form", async () => {
  const { user, goBack } = open("/transactions")
  await expectList(...everything)
  const text = screen.getByLabelText("Description or Merchant")
  await user.type(text, "keells{Enter}")
  await expectList("KEELLS 0042")
  await user.clear(text)
  await user.type(text, "fee{Enter}")
  await expectList("MONTHLY FEE")
  // Nothing changed, so this must not need a step of its own.
  await user.click(button("Filter"))

  await goBack()
  await expectList("KEELLS 0042")
  expect(text).toHaveValue("keells")

  await goBack()
  await expectList(...everything)
  expect(text).toHaveValue("")
})

test("the page links keep the filters, and a new filter starts at page 1", async () => {
  const { user, address } = open("/transactions?text=bus", [
    ...busRides(60),
    pay,
  ])
  await screen.findByText("60 Transactions")

  await user.click(screen.getByRole("link", { name: "Page 2" }))
  await screen.findByText("Bus 10")
  expect(address()).toBe("/transactions?text=bus&page=2")

  await user.type(screen.getByLabelText("Description or Merchant"), " 6")
  await user.click(button("Filter"))
  await expectList("Bus 60", "Bus 6")
  expect(address()).toBe("/transactions?text=bus+6")
})

test("a page past the end leads to the last one that matches", async () => {
  const { address } = open("/transactions?page=9&text=bus", busRides(60))

  await screen.findByText("Bus 10")
  expect(address()).toBe("/transactions?page=2&text=bus")
})

test("says so when nothing matches, and the filters can be cleared", async () => {
  const { user, address } = open("/transactions?text=tea&page=2")
  expect(
    await screen.findByText("No Transactions match these filters."),
  ).toBeVisible()
  expect(screen.queryByText(/no Transactions yet/)).not.toBeInTheDocument()

  await user.click(button("Clear filters"))

  await expectList(...everything)
  expect(address()).toBe("/transactions")
  expect(screen.getByLabelText("Description or Merchant")).toHaveValue("")
})

test("clearing also removes what was typed but not applied", async () => {
  const { user } = open("/transactions")
  await expectList(...everything)
  await user.type(screen.getByLabelText("Amount from"), "abc{Enter}")
  await waitFor(() =>
    expect(screen.getByLabelText("Amount from")).toBeInvalid(),
  )

  await user.click(button("Clear filters"))

  expect(screen.getByLabelText("Amount from")).toHaveValue("")
  expect(screen.getByLabelText("Amount from")).toBeValid()
})

test("while the next list loads, it doesn't say that nothing was found", async () => {
  const { user } = open("/transactions?text=tea")
  await screen.findByText("No Transactions match these filters.")
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  api.use(
    http.get("/api/transactions", async () => {
      await waiting
    }),
  )

  await user.click(button("Clear filters"))

  expect(screen.getByRole("status")).toHaveTextContent("Loading…")
  expect(screen.queryByText(/no Transactions/i)).not.toBeInTheDocument()
  answer()
  await expectList(...everything)
})

test("amounts may have commas, which the address leaves out", async () => {
  const { user, address } = open("/transactions")
  await expectList(...everything)

  await user.type(screen.getByLabelText("Amount from"), "1,250.00{Enter}")

  await expectList("ACME PAYROLL")
  expect(address()).toBe("/transactions?amount_min=1250.00")
})

test.each([
  ["Amount from", "1,25", "Enter an amount such as -1,250.00."],
  ["Amount to", "abc", "Enter an amount such as -1,250.00."],
  ["Date from", "0026-11-03", "Enter the year with four digits."],
  ["Date to", "0026-11-03", "Enter the year with four digits."],
])("%s refuses %s, and the list stays", async (label, typed, message) => {
  const { user, address } = open("/transactions")
  await expectList(...everything)

  await user.type(screen.getByLabelText(label), typed)
  await user.click(button("Filter"))

  await waitFor(() =>
    expect(screen.getByLabelText(label)).toHaveAccessibleDescription(message),
  )
  expect(address()).toBe("/transactions")
  await expectList(...everything)
})

test.each([
  ["Date", "2026-11-03", "2026-11-02", "This is before the first date."],
  ["Amount", "-3", "-10.00", "This is below the first amount."],
])("a %s range can't end before it starts", async (name, from, to, message) => {
  const { user, address } = open("/transactions")
  await expectList(...everything)

  await user.type(screen.getByLabelText(`${name} from`), from)
  await user.type(screen.getByLabelText(`${name} to`), to)
  await user.click(button("Filter"))

  await waitFor(() =>
    expect(screen.getByLabelText(`${name} to`)).toHaveAccessibleDescription(
      message,
    ),
  )
  expect(address()).toBe("/transactions")
})

test.each([
  ["Date", "2026-12-31"],
  ["Amount", "1250"],
])("a %s range can start and end at the same one", async (name, value) => {
  const { user } = open("/transactions")
  await expectList(...everything)

  await user.type(screen.getByLabelText(`${name} from`), value)
  await user.type(screen.getByLabelText(`${name} to`), value)
  await user.click(button("Filter"))

  await expectList("ACME PAYROLL")
})

test.each([
  "account_id=banana",
  "account_id=0",
  "category_id=1.5",
  "category_id=99999999999999999999",
  "date_from=banana",
  "date_to=2026-02-30",
  "amount_min=banana",
  "amount_max=1.505",
  "text=",
  "text=++",
  "sort=amount",
])("%s in the address is no filter", async (search) => {
  open(`/transactions?${search}`)

  await expectList(...everything)
})

test("an Account or Category that doesn't exist is explained", async () => {
  const { user } = open("/transactions?account_id=999")
  api.use(
    http.get("/api/transactions", ({ request }) =>
      request.url.includes("account_id=999")
        ? errorReply(404, "not_found", "Nothing exists at this address.")
        : undefined,
    ),
  )

  expect(
    await screen.findByText(
      "The Account or Category in these filters doesn't exist.",
    ),
  ).toBeVisible()
  await user.click(button("Clear filters"))

  await expectList(...everything)
})

test("going back to a Category deleted since doesn't show its old list", async () => {
  const { goTo, goBack } = open(`/transactions?category_id=${groceries.id}`)
  await expectList("KEELLS 0042")
  await goTo("/categories")
  api.use(
    http.get("/api/transactions", () =>
      errorReply(404, "not_found", "Nothing exists at this address."),
    ),
  )

  await goBack()

  expect(
    await screen.findByText(/in these filters doesn't exist/),
  ).toBeVisible()
  expect(screen.queryByText("KEELLS 0042")).not.toBeInTheDocument()
  expect(screen.queryByText(/Nothing exists/)).not.toBeInTheDocument()
})

test("choosing an Account on the Accounts page opens its Transactions", async () => {
  const { user, address } = open("/accounts")

  await user.click(await screen.findByRole("link", { name: "Visa" }))

  await expectList("KEELLS 0042")
  expect(address()).toBe(`/transactions?account_id=${visa.id}`)
  expect(screen.getByLabelText("Account")).toHaveDisplayValue("Visa")
})
