import { Navigate, type RouteObject } from "react-router"

import { AccountsPage } from "@/accounts/AccountsPage"
import { LogInPage } from "@/auth/LogInPage"
import { RequireLogin } from "@/auth/RequireLogin"
import { SignUpPage } from "@/auth/SignUpPage"
import { CategoriesPage } from "@/categories/CategoriesPage"
import { NotFoundPage } from "@/components/NotFoundPage"
import { TransactionsPage } from "@/transactions/TransactionsPage"
import { SettingsPage } from "@/users/SettingsPage"

/** Which page each address shows. */
export const routes: RouteObject[] = [
  { path: "/sign-up", element: <SignUpPage /> },
  { path: "/log-in", element: <LogInPage /> },
  {
    // Every other page belongs in here.
    element: <RequireLogin />,
    children: [
      { path: "/", element: <Navigate to="/accounts" replace /> },
      { path: "/accounts", element: <AccountsPage /> },
      { path: "/transactions", element: <TransactionsPage /> },
      { path: "/categories", element: <CategoriesPage /> },
      { path: "/settings", element: <SettingsPage /> },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
]
