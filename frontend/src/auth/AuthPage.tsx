import type { ReactNode } from "react"

/** The frame that Sign up and Log in share. */
export function AuthPage({
  title,
  children,
}: {
  title: string
  children: ReactNode
}) {
  return (
    <main className="mx-auto w-full max-w-sm space-y-6 px-4 py-12 sm:py-24">
      <div className="space-y-1">
        <p className="text-sm text-muted-foreground">FinTrack</p>
        <h1 className="text-2xl font-semibold">{title}</h1>
      </div>
      {children}
    </main>
  )
}
