import { useEffect, useState } from "react"

import { checkHealth } from "@/api/generated"
import { Button } from "@/components/ui/button"

type ApiState = "checking" | "working" | "unreachable"

const MESSAGES: Record<ApiState, string> = {
  checking: "Checking the API…",
  working: "The API is working.",
  unreachable: "The API can't be reached.",
}

async function findApiState(): Promise<ApiState> {
  const { data } = await checkHealth()
  return data?.status === "ok" ? "working" : "unreachable"
}

/** Shows that the app and the API are connected, until Sign up and Log in replace it. */
export function StartPage() {
  const [apiState, setApiState] = useState<ApiState>("checking")

  useEffect(() => {
    void findApiState().then(setApiState)
  }, [])

  async function tryAgain() {
    setApiState("checking")
    setApiState(await findApiState())
  }

  return (
    <main className="mx-auto max-w-md space-y-4 p-8">
      <h1 className="text-2xl font-semibold">FinTrack</h1>
      <p role="status">{MESSAGES[apiState]}</p>
      {apiState === "unreachable" && (
        <Button onClick={tryAgain}>Try again</Button>
      )}
    </main>
  )
}
