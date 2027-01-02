import {
  type QueryKey,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query"

/**
 * A change to what the API keeps, and the keys of the lists it makes out of date. It counts as
 * finished once those on screen have been fetched again, so a dialog that closes then shows the
 * new values behind it.
 */
export function useChange<Input, Reply>(
  outOfDate: QueryKey[],
  change: (input: Input) => Promise<Reply>,
) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: change,
    onSuccess: () =>
      Promise.all(
        outOfDate.map((queryKey) =>
          queryClient.invalidateQueries({ queryKey }),
        ),
      ),
  })
}
