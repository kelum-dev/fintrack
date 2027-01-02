import { QueryClientProvider } from "@tanstack/react-query"
import { type ComponentProps, useState } from "react"
import { RouterProvider } from "react-router/dom"

import { createQueryClient } from "@/api/queryClient"

type Props = Pick<ComponentProps<typeof RouterProvider>, "router">

/** The whole app. The tests give it a router that works without a browser's address bar. */
export function App({ router }: Props) {
  const [queryClient] = useState(createQueryClient)
  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  )
}
