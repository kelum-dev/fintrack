import { type QueryClient, useQuery } from "@tanstack/react-query"
import { useOutletContext } from "react-router"

import { ApiError, ask } from "@/api/ask"
import { showMe, type UserReply } from "@/api/generated"

// Scripts can't read the login cookie, so the only way to know who is logged in is to ask the API.
// The answer is kept under this key: a User, or null for nobody.
const LOGGED_IN_USER = ["logged-in-user"]

export function isNotLoggedIn(error: unknown): boolean {
  // The status isn't enough, because a wrong password is a 401 too.
  return error instanceof ApiError && error.code === "not_logged_in"
}

/** Forgets everything kept from the API, except who is logged in. */
function forgetData(queryClient: QueryClient) {
  queryClient.removeQueries({
    predicate: (query) => query.queryKey[0] !== LOGGED_IN_USER[0],
  })
}

/**
 * Call this after every login and log-out, and after a change to the User. What was kept stays only
 * if it belongs to the same User, so nothing is left behind for the next one to see.
 */
export function setLoggedInUser(
  queryClient: QueryClient,
  user: UserReply | null,
) {
  const before = queryClient.getQueryData<UserReply | null>(LOGGED_IN_USER)
  // An answer still on its way is about the User before.
  void queryClient.cancelQueries({ queryKey: LOGGED_IN_USER })
  queryClient.setQueryData(LOGGED_IN_USER, user)
  if (before?.id !== user?.id) forgetData(queryClient)
}

async function findLoggedInUser(queryClient: QueryClient) {
  const before = queryClient.getQueryData<UserReply | null>(LOGGED_IN_USER)
  const user = await ask(showMe()).catch((error: unknown) => {
    if (isNotLoggedIn(error)) return null
    throw error
  })
  // The login expired, or someone else logged in from another tab.
  if (before?.id !== user?.id) forgetData(queryClient)
  return user
}

export function useLoggedInUser() {
  return useQuery({
    queryKey: LOGGED_IN_USER,
    queryFn: ({ client }) => findLoggedInUser(client),
  })
}

/** The logged-in User, for any page inside RequireLogin. Layout hands it down. */
export function useUser() {
  return useOutletContext<UserReply>()
}
