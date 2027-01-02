import { zodResolver } from "@hookform/resolvers/zod"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useForm } from "react-hook-form"
import { Link, useNavigate } from "react-router"
import { z } from "zod"

import { ask } from "@/api/ask"
import { register, type SignUpRequest } from "@/api/generated"
import { AuthPage } from "@/auth/AuthPage"
import { setLoggedInUser } from "@/auth/login"
import { ErrorMessage } from "@/components/ErrorMessage"
import { FormField } from "@/components/FormField"
import { markFields } from "@/components/markFields"
import { Button } from "@/components/ui/button"
import { FieldGroup } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { CURRENCIES, CURRENCY_NAMES } from "@/users/currencies"

// Counts an emoji as one character, as the API does. `length` counts most of them as two.
const characters = (text: string) => [...text].length

// Quick help while filling in the form. The API checks everything again, and knows more rules.
const signUpForm = z.object({
  email: z
    .string()
    .min(1, "Enter your email.")
    .regex(
      /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
      "Enter an email such as ana@example.com.",
    ),
  password: z
    .string()
    .refine((text) => characters(text) >= 12, "Use at least 12 characters.")
    .refine((text) => characters(text) <= 128, "Use at most 128 characters."),
  base_currency: z.enum(CURRENCIES, "Choose a currency."),
})

export function SignUpPage() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const form = useForm({
    resolver: zodResolver(signUpForm),
    defaultValues: { email: "", password: "" },
  })
  const { errors } = form.formState
  const signUp = useMutation({
    mutationFn: (body: SignUpRequest) => ask(register({ body })),
    onSuccess: (user) => {
      setLoggedInUser(queryClient, user)
      void navigate("/accounts", { replace: true })
    },
    onError: (error) => markFields(form, error),
  })

  return (
    <AuthPage title="Sign up">
      {/* noValidate: our own messages appear instead of the browser's. */}
      <form
        noValidate
        onSubmit={form.handleSubmit((values) => signUp.mutate(values))}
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
                autoComplete="new-password"
                {...inputProps}
                {...form.register("password")}
              />
            )}
          </FormField>
          <FormField label="Base currency" problem={errors.base_currency}>
            {(inputProps) => (
              <NativeSelect
                className="w-full"
                {...inputProps}
                {...form.register("base_currency")}
              >
                <NativeSelectOption value="">
                  Choose a currency
                </NativeSelectOption>
                {CURRENCIES.map((currency) => (
                  <NativeSelectOption key={currency} value={currency}>
                    {currency} – {CURRENCY_NAMES[currency]}
                  </NativeSelectOption>
                ))}
              </NativeSelect>
            )}
          </FormField>
          {signUp.error && <ErrorMessage error={signUp.error} />}
          <Button type="submit" disabled={signUp.isPending}>
            Sign up
          </Button>
        </FieldGroup>
      </form>
      <p className="text-sm text-muted-foreground">
        Already signed up?{" "}
        <Link to="/log-in" className="underline underline-offset-4">
          Log in
        </Link>
      </p>
    </AuthPage>
  )
}
