import { http, HttpResponse } from "msw"

import type {
  NewTransaction,
  TransactionChanges,
  TransactionReply,
} from "@/api/generated"
import { everyday, oldSavings, visa } from "@/testing/accounts"
import { api } from "@/testing/api"
import { groceries, salary } from "@/testing/categories"
import { errorReply } from "@/testing/login"

const plain = {
  merchant: null,
  category_id: null,
  note: null,
  transfer_id: null,
}

export const pay: TransactionReply = {
  ...plain,
  id: 21,
  account_id: everyday.id,
  date: "2026-12-31",
  amount: "1250.00",
  description: "ACME PAYROLL",
  category_id: salary.id,
}
export const shopping: TransactionReply = {
  ...plain,
  id: 22,
  account_id: visa.id,
  date: "2027-01-01",
  amount: "-4.00",
  description: "KEELLS 0042",
  merchant: "Keells",
  category_id: groceries.id,
  note: "Milk and bread",
}
/** In an archived Account, and without any of the details that can be left out. */
export const oldFee: TransactionReply = {
  ...plain,
  id: 20,
  account_id: oldSavings.id,
  date: "2026-06-30",
  amount: "-2.50",
  description: "MONTHLY FEE",
}
/** The two Transactions of one Transfer, from Everyday to Visa. */
export const transferOut: TransactionReply = {
  ...plain,
  id: 23,
  account_id: everyday.id,
  date: "2027-01-02",
  amount: "-50.00",
  description: "Transfer",
  transfer_id: 5,
}
export const transferIn: TransactionReply = {
  ...transferOut,
  id: 24,
  account_id: visa.id,
  amount: "50.00",
}

/** This many Transactions on one day, called "Bus 1", "Bus 2" and so on. The last is the newest. */
export const busRides = (count: number): TransactionReply[] =>
  Array.from({ length: count }, (_, index) => ({
    ...oldFee,
    id: 1000 + index,
    account_id: everyday.id,
    description: `Bus ${index + 1}`,
  }))

const newestFirst = (a: TransactionReply, b: TransactionReply) =>
  b.date.localeCompare(a.date) || b.id - a.id

/** The API always replies with two decimal places. Test amounts are small, so a number is exact. */
const asReply = (amount: string) => Number(amount).toFixed(2)

/** Whether a Transaction matches every filter in the query. A parent Category finds only its own. */
function matches(transaction: TransactionReply, query: URLSearchParams) {
  const { date, amount, description, merchant } = transaction
  const text = query.get("text")?.toLowerCase() ?? ""
  return (
    date >= (query.get("date_from") ?? "") &&
    date <= (query.get("date_to") ?? "9999") &&
    Number(amount) >= Number(query.get("amount_min") ?? -Infinity) &&
    Number(amount) <= Number(query.get("amount_max") ?? Infinity) &&
    [String(transaction.account_id), null].includes(query.get("account_id")) &&
    [String(transaction.category_id), null].includes(
      query.get("category_id"),
    ) &&
    [description, merchant ?? ""].some((part) =>
      part.toLowerCase().includes(text),
    )
  )
}

/**
 * Stands in for the Transactions routes, starting with these Transactions. As in the API, an empty
 * filter is refused. What it returns holds the Transactions as they are now, and the body of every
 * change that was sent.
 */
export function standInForTransactions(...transactions: TransactionReply[]) {
  const state = { transactions, sent: [] as unknown[] }
  const find = (id: unknown) =>
    state.transactions.find((transaction) => transaction.id === Number(id))!
  api.use(
    http.get("/api/transactions", ({ request }) => {
      const query = new URL(request.url).searchParams
      if ([...query.values()].includes("")) {
        return errorReply(422, "invalid_input", "Some fields need fixing.")
      }
      const found = state.transactions.filter((each) => matches(each, query))
      const page = Number(query.get("page") ?? 1)
      const page_size = Number(query.get("page_size") ?? 50)
      return HttpResponse.json({
        items: found
          .toSorted(newestFirst)
          .slice((page - 1) * page_size, page * page_size),
        total: found.length,
        page,
        page_size,
      })
    }),
    http.post<never, NewTransaction>(
      "/api/transactions",
      async ({ request }) => {
        const body = await request.json()
        state.sent.push(body)
        const transaction: TransactionReply = {
          ...plain,
          ...body,
          id: 2000 + state.transactions.length,
          amount: asReply(body.amount),
        }
        state.transactions = [...state.transactions, transaction]
        return HttpResponse.json(transaction, { status: 201 })
      },
    ),
    http.patch<{ id: string }, TransactionChanges>(
      "/api/transactions/:id",
      async ({ request, params }) => {
        const body = await request.json()
        state.sent.push(body)
        const before = find(params.id)
        const after = { ...before, ...body } as TransactionReply
        after.amount = asReply(after.amount)
        state.transactions = state.transactions.map((transaction) =>
          transaction === before ? after : transaction,
        )
        return HttpResponse.json(after)
      },
    ),
    http.delete("/api/transactions/:id", ({ params }) => {
      const gone = find(params.id)
      state.transactions = state.transactions.filter(
        (transaction) => transaction !== gone,
      )
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return state
}
