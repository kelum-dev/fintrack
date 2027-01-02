import { http, HttpResponse } from "msw"

import type { AccountChanges, AccountReply, NewAccount } from "@/api/generated"
import { api } from "@/testing/api"

export const everyday: AccountReply = {
  id: 7,
  name: "Everyday",
  type: "checking",
  opening_balance: "1000.00",
  balance: "1250.00",
  archived: false,
}
export const visa: AccountReply = {
  id: 8,
  name: "Visa",
  type: "credit_card",
  opening_balance: "-300.00",
  balance: "-304.00",
  archived: false,
}
export const oldSavings: AccountReply = {
  id: 9,
  name: "Old savings",
  type: "savings",
  opening_balance: "0.00",
  balance: "0.00",
  archived: true,
}

/** The API always replies with two decimal places. Test amounts are small, so a number is exact. */
const asReply = (amount = "0") => Number(amount).toFixed(2)

/**
 * Stands in for the Accounts routes, starting with these Accounts. None has Transactions, so the
 * balance follows the opening balance. What it returns holds the Accounts as they are now, and
 * the body of every change that was sent.
 */
export function standInForAccounts(...accounts: AccountReply[]) {
  const state = { accounts, sent: [] as unknown[] }
  const find = (id: unknown) =>
    state.accounts.find((account) => account.id === Number(id))!
  api.use(
    http.get("/api/accounts", ({ request }) => {
      const all =
        new URL(request.url).searchParams.get("include_archived") === "true"
      return HttpResponse.json(
        state.accounts.filter((account) => all || !account.archived),
      )
    }),
    http.post<never, NewAccount>("/api/accounts", async ({ request }) => {
      const body = await request.json()
      state.sent.push(body)
      const opening_balance = asReply(body.opening_balance)
      const account: AccountReply = {
        ...body,
        id: 100 + state.accounts.length,
        opening_balance,
        balance: opening_balance,
        archived: false,
      }
      state.accounts = [...state.accounts, account]
      return HttpResponse.json(account, { status: 201 })
    }),
    http.patch<{ id: string }, AccountChanges>(
      "/api/accounts/:id",
      async ({ request, params }) => {
        const body = await request.json()
        state.sent.push(body)
        const before = find(params.id)
        const after = { ...before, ...body } as AccountReply
        if (body.opening_balance) {
          after.opening_balance = asReply(body.opening_balance)
          after.balance = after.opening_balance
        }
        state.accounts = state.accounts.map((account) =>
          account === before ? after : account,
        )
        return HttpResponse.json(after)
      },
    ),
    http.delete("/api/accounts/:id", ({ params }) => {
      const gone = find(params.id)
      state.accounts = state.accounts.filter((account) => account !== gone)
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return state
}
