import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query"

import { isNotLoggedIn, setLoggedInUser } from "@/auth/login"

/** Makes the store that keeps what the API sent, and that every page reads from. */
export function createQueryClient(): QueryClient {
  // Any request can find that the login has expired. RequireLogin then shows Log in.
  function onError(error: unknown) {
    if (isNotLoggedIn(error)) setLoggedInUser(queryClient, null)
  }
  const queryClient = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      // "always": without it, requests wait while the computer is offline, although the API may be
      // on the same computer. Pages would say "Loading…" for ever.
      // No retries: an error appears at once, with a button to try again.
      queries: { networkMode: "always", retry: false },
      mutations: { networkMode: "always" },
    },
  })
  return queryClient
}
