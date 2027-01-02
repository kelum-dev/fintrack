import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { http, HttpResponse } from "msw"
import { expect, test } from "vitest"

import type { CheckHealthResponse } from "@/api/generated"
import { StartPage } from "@/start/StartPage"
import { api } from "@/testing/api"

const working = http.get("/api/health", () =>
  HttpResponse.json<CheckHealthResponse>({ status: "ok" }),
)
const unreachable = http.get("/api/health", () => HttpResponse.error())
// What Vite answers when the API isn't running.
const notRunning = http.get(
  "/api/health",
  () => new HttpResponse(null, { status: 502 }),
)
// What Vite answers for an address that is neither a file nor under /api.
const notTheApi = http.get("/api/health", () =>
  HttpResponse.html("<!doctype html><title>FinTrack</title>"),
)

test("says that the API is working", async () => {
  api.use(working)

  render(<StartPage />)

  expect(screen.getByText("Checking the API…")).toBeVisible()
  expect(await screen.findByText("The API is working.")).toBeVisible()
})

test.each([
  ["the connection fails", unreachable],
  ["the API isn't running", notRunning],
  ["something else answers", notTheApi],
])("offers to try again when %s", async (_reason, problem) => {
  const user = userEvent.setup()
  api.use(problem)
  render(<StartPage />)
  expect(await screen.findByText("The API can't be reached.")).toBeVisible()

  api.use(working)
  await user.click(screen.getByRole("button", { name: "Try again" }))

  expect(await screen.findByText("The API is working.")).toBeVisible()
})
