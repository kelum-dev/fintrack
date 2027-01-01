import "@testing-library/jest-dom/vitest"
import { cleanup } from "@testing-library/react"
import { afterAll, afterEach, beforeAll } from "vitest"

import { api } from "@/testing/api"

// A browser completes an address such as /api/health by itself. Node.js, which runs the tests,
// doesn't, so this does it the same way. The code under test keeps its own addresses.
globalThis.Request = class extends Request {
  constructor(input: RequestInfo | URL, init?: RequestInit) {
    super(
      typeof input === "string" ? new URL(input, window.location.href) : input,
      init,
    )
  }
}

beforeAll(() => api.listen({ onUnhandledFrame: "error" }))

afterEach(() => {
  cleanup()
  api.resetHandlers()
})

afterAll(() => api.close())
