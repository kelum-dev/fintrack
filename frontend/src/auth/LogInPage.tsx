import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useForm } from "react-hook-form"
import { Link, useLocation, useNavigate } from "react-router"
import { z } from "zod"

import { ask } from "@/api/ask"
import { login, type LoginRequest } from "@/api/generated"
import { AuthPage } from "@/auth/AuthPage"
import { setLoggedInUser } from "@/auth/login"
import { ErrorMessage } from "@/components/ErrorMessage"
import { FormField } from "@/components/FormField"
import { markFields } from "@/components/markFields"
import { Button } from "@/components/ui/button"
import { FieldGroup } from "@/components/ui/field"
import { Input } from "@/components/ui/input"

const logInForm = z.object({
  email: z.string().min(1, "Enter your email."),
  password: z.string().min(1, "Enter your password."),
})

/**
 * What RequireLogin leaves for this page: the address the person asked for. It travels beside the
 * address and not inside it, so a link from someone else can't choose where a login leads.
 */
export type LogInState = { returnTo: string } | null

export function LogInPage() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const state = useLocation().state as LogInState
  const form = useForm({
    resolver: zodResolver(logInForm),
    defaultValues: { email: "", password: "" },
  })
  const { errors } = form.formState
  const logIn = useMutation({
    mutationFn: (body: LoginRequest) => ask(login({ body })),
    onSuccess: (user) => {
      setLoggedInUser(queryClient, user)
      void navigate(state?.returnTo ?? "/accounts", { replace: true })
    },
    onError: (error) => markFields(form, error),
  })

  return (
    <AuthPage title="Log in">
      <form
        noValidate
        onSubmit={form.handleSubmit((values) => logIn.mutate(values))}
      >
        <FieldGroup>
          <FormField label="Email" problem={errors.email}>
            {(inputProps) => (
              <Input
                type="email"
                autoComplete="email"
                {...inputProps}
                {...form.register("email")}
              />
            )}
          </FormField>
          <FormField label="Password" problem={errors.password}>
            {(inputProps) => (
              <Input
                type="password"
                autoComplete="current-password"
                {...inputProps}
                {...form.register("password")}
              />
            )}
          </FormField>
          {logIn.error && <ErrorMessage error={logIn.error} />}
          <Button type="submit" disabled={logIn.isPending}>
            Log in
          </Button>
        </FieldGroup>
      </form>
      <p className="text-sm text-muted-foreground">
        New to FinTrack?{" "}
        <Link to="/sign-up" className="underline underline-offset-4">
          Sign up
        </Link>
      </p>
    </AuthPage>
  )
}
