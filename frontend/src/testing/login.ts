import { http, HttpResponse } from "msw"

import type {
  ErrorReply,
  LoginRequest,
  UserChanges,
  UserReply,
} from "@/api/generated"
import { api } from "@/testing/api"

export const ana: UserReply = {
  id: 1,
  email: "ana@example.com",
  base_currency: "LKR",
}
export const ben: UserReply = {
  id: 2,
  email: "ben@example.com",
  base_currency: "AUD",
}

export function errorReply(
  status: number,
  code: string,
  message: string,
  fields?: string[],
) {
  return HttpResponse.json<ErrorReply>(
    { code, message, request_number: "request-77", fields },
    { status },
  )
}

export const notLoggedIn = () =>
  errorReply(401, "not_logged_in", "Log in to continue.")

/**
 * Stands in for the login and User routes, for Ana and Ben with any password. What it returns remembers
 * who is logged in, as the cookie does. Setting `user` to null is a login that expired.
 *
 * Accounts, the page after a login, is empty until a test prepares something else for it.
 */
export function standInForLogin(user: UserReply | null = null) {
  const login = { user }
  api.use(
    http.get("/api/users/me", () =>
      login.user ? HttpResponse.json(login.user) : notLoggedIn(),
    ),
    http.patch<never, UserChanges>("/api/users/me", async ({ request }) => {
      if (!login.user) return notLoggedIn()
      login.user = { ...login.user, ...(await request.json()) }
      return HttpResponse.json(login.user)
    }),
    http.post<never, LoginRequest>("/api/auth/login", async ({ request }) => {
      const { email } = await request.json()
      login.user = email === ben.email ? ben : ana
      return HttpResponse.json(login.user)
    }),
    http.post("/api/auth/logout", () => {
      login.user = null
      return new HttpResponse(null, { status: 204 })
    }),
    http.get("/api/accounts", () =>
      login.user ? HttpResponse.json([]) : notLoggedIn(),
    ),
  )
  return login
}
