import { http, HttpResponse } from "msw"

import type {
  NewTransfer,
  TransactionReply,
  TransferChanges,
  TransferReply,
} from "@/api/generated"
import { api } from "@/testing/api"
import { transferOut } from "@/testing/transactions"

/** A Transfer as its two Transactions, money out first. */
function asRows(transfer: TransferReply): TransactionReply[] {
  const { id, from_account_id, to_account_id, date, note } = transfer
  // Test amounts are small, so a number is exact.
  const amount = Number(transfer.amount).toFixed(2)
  const shared = { ...transferOut, transfer_id: id, date, note }
  return [
    {
      ...shared,
      id: id * 1000,
      account_id: from_account_id,
      amount: `-${amount}`,
    },
    { ...shared, id: id * 1000 + 1, account_id: to_account_id, amount },
  ]
}

/**
 * Stands in for the Transfers routes. As in the API, a Transfer is only its two Transactions, so
 * this works on those that standInForTransactions returned. What it returns holds the body of
 * every change that was sent.
 */
export function standInForTransfers(state: {
  transactions: TransactionReply[]
}) {
  const sent: unknown[] = []
  const without = (id: number) =>
    state.transactions.filter(({ transfer_id }) => transfer_id !== id)
  const find = (id: number): TransferReply => {
    const rows = state.transactions.filter((row) => row.transfer_id === id)
    const moneyOut = rows.find(({ amount }) => amount.startsWith("-"))!
    const moneyIn = rows.find((row) => row !== moneyOut)!
    const { date, note } = moneyOut
    return {
      id,
      from_account_id: moneyOut.account_id,
      to_account_id: moneyIn.account_id,
      date,
      amount: moneyIn.amount,
      note,
    }
  }
  api.use(
    http.post<never, NewTransfer>("/api/transfers", async ({ request }) => {
      const body = await request.json()
      sent.push(body)
      const transfer = { note: null, ...body, id: 50 + sent.length }
      state.transactions = [...state.transactions, ...asRows(transfer)]
      return HttpResponse.json(find(transfer.id), { status: 201 })
    }),
    http.get("/api/transfers/:id", ({ params }) =>
      HttpResponse.json(find(Number(params.id))),
    ),
    http.patch<{ id: string }, TransferChanges>(
      "/api/transfers/:id",
      async ({ request, params }) => {
        const id = Number(params.id)
        const body = await request.json()
        sent.push(body)
        const after = { ...find(id), ...body } as TransferReply
        state.transactions = [...without(id), ...asRows(after)]
        return HttpResponse.json(find(id))
      },
    ),
    http.delete("/api/transfers/:id", ({ params }) => {
      state.transactions = without(Number(params.id))
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return { sent }
}
