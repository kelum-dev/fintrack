import { useQuery } from "@tanstack/react-query"

import { ask } from "@/api/ask"
import {
  addTransfer,
  changeTransfer,
  deleteTransfer,
  type NewTransfer,
  showTransfer,
  type TransferChanges,
} from "@/api/generated"
import { useChange } from "@/api/useChange"
import { AFFECTED } from "@/transactions/transactions"

/**
 * One Transfer, for a form to start from. It is fetched each time the form opens, and then left
 * alone, so that a newer answer can't replace what is being typed. Without an id it does nothing.
 */
export function useTransfer(id: number | undefined) {
  return useQuery({
    queryKey: ["transfers", id],
    queryFn: () => ask(showTransfer({ path: { transfer_id: id! } })),
    enabled: id !== undefined,
    staleTime: Infinity,
    gcTime: 0,
  })
}

export const useAddTransfer = () =>
  useChange(AFFECTED, (body: NewTransfer) => ask(addTransfer({ body })))

export const useChangeTransfer = () =>
  useChange(AFFECTED, ({ id, ...body }: TransferChanges & { id: number }) =>
    ask(changeTransfer({ path: { transfer_id: id }, body })),
  )

export const useDeleteTransfer = () =>
  useChange(AFFECTED, (id: number) =>
    ask(deleteTransfer({ path: { transfer_id: id } })),
  )
