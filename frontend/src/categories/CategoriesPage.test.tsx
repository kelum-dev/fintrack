import { screen, waitFor, within } from "@testing-library/react"
import type { UserEvent } from "@testing-library/user-event"
import { delay, http, HttpResponse } from "msw"
import { expect, test } from "vitest"

import type { CategoryReply } from "@/api/generated"
import { api } from "@/testing/api"
import { openApp } from "@/testing/app"
import {
  chess,
  food,
  groceries,
  hobbies,
  salary,
  standInForCategories,
} from "@/testing/categories"
import { ana, errorReply, standInForLogin } from "@/testing/login"

const system = [food, groceries, salary]

function openCategories(...categories: CategoryReply[]) {
  standInForLogin(ana)
  const state = standInForCategories(...categories)
  return { state, ...openApp("/categories") }
}

const button = (name: string) => screen.getByRole("button", { name })
const findButton = (name: string) => screen.findByRole("button", { name })

/** The part of the page for one kind, "Spending" or "Income". */
const part = async (name: string) =>
  within(await screen.findByRole("region", { name }))

/** The list item of a top-level Category, which holds its children too. */
function item(name: string) {
  const found = screen.getByText(name).closest("li")
  expect(found).not.toBeNull()
  return within(found!)
}

const parents = () =>
  within(screen.getByLabelText("Parent"))
    .getAllByRole("option")
    .map((option) => option.textContent)

async function fillIn(
  user: UserEvent,
  { name, parent }: { name?: string; parent?: string },
) {
  if (name !== undefined) {
    await user.clear(screen.getByLabelText("Name"))
    if (name) await user.type(screen.getByLabelText("Name"), name)
  }
  if (parent) await user.selectOptions(screen.getByLabelText("Parent"), parent)
}

test("the menu leads to Categories", async () => {
  standInForLogin(ana)
  standInForCategories(...system)
  const { user } = openApp("/accounts")

  await user.click(await screen.findByRole("link", { name: "Categories" }))

  expect(
    await screen.findByRole("heading", { name: "Categories" }),
  ).toBeVisible()
})

test("shows two levels, with spending and income apart", async () => {
  openCategories(...system, hobbies, chess)

  const spending = await part("Spending")
  const income = await part("Income")
  expect(spending.getByText("Food")).toBeVisible()
  expect(spending.queryByText("Salary")).not.toBeInTheDocument()
  expect(income.getByText("Salary")).toBeVisible()
  expect(income.queryByText("Food")).not.toBeInTheDocument()

  expect(item("Food").getByText("Groceries")).toBeVisible()
  expect(item("Food").queryByText("Chess")).not.toBeInTheDocument()
  expect(item("Hobbies").getByText("Chess")).toBeVisible()
  expect(screen.getAllByText("Groceries")).toHaveLength(1)
})

test("only the User's own Categories can be changed", async () => {
  openCategories(...system, { ...chess, parent_id: food.id })
  await part("Spending")

  const names = screen
    .getAllByRole("button", { name: /^(Edit|Delete) / })
    .map((found) => found.getAttribute("aria-label"))
  expect(names).toEqual(["Edit Chess", "Delete Chess"])
})

test("says it is loading, and a failure can be tried again", async () => {
  standInForLogin(ana)
  api.use(
    http.get("/api/categories", async () => {
      await delay(50)
      return errorReply(
        500,
        "internal_error",
        "Something went wrong on our side.",
      )
    }),
  )
  const { user } = openApp("/categories")
  await screen.findByRole("heading", { name: "Categories" })
  expect(screen.getByRole("status")).toHaveTextContent("Loading…")
  expect(await screen.findByText(/request-77/)).toBeVisible()
  // The form offers the Categories as parents, so it waits for them.
  expect(button("Add Category")).toBeDisabled()

  standInForCategories(...system)
  await user.click(button("Try again"))

  expect(await screen.findByText("Food")).toBeVisible()
  expect(screen.queryByText(/request-77/)).not.toBeInTheDocument()
  expect(button("Add Category")).toBeEnabled()
})

test("adds a Category at the top level", async () => {
  const { user, state } = openCategories(...system)
  await part("Income")

  await user.click(button("Add Category"))
  await fillIn(user, { name: " Rent ", parent: "No parent, for income" })
  await user.click(button("Save"))

  expect(await (await part("Income")).findByText("Rent")).toBeInTheDocument()
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument()
  expect(state.sent).toEqual([{ name: "Rent", kind: "income" }])
})

test("adds a Category under a system one", async () => {
  const { user, state } = openCategories(...system)
  await part("Spending")

  await user.click(button("Add Category"))
  expect(parents()).toEqual([
    "Choose a parent",
    "No parent, for spending",
    "Food",
    "No parent, for income",
    "Salary",
  ])
  await fillIn(user, { name: "Snacks", parent: "Food" })
  await user.click(button("Save"))

  await screen.findByText("Snacks")
  expect(item("Food").getByText("Snacks")).toBeInTheDocument()
  expect(state.sent).toEqual([{ name: "Snacks", parent_id: food.id }])
})

test("an empty form says what each field needs, and sends nothing", async () => {
  const { user, state } = openCategories(...system)
  await part("Spending")

  await user.click(button("Add Category"))
  await user.click(button("Save"))

  expect(await screen.findByText("Enter a name.")).toBeInTheDocument()
  expect(screen.getByLabelText("Name")).toHaveAccessibleDescription(
    "Enter a name.",
  )
  expect(screen.getByLabelText("Parent")).toHaveAccessibleDescription(
    "Choose a parent, or none.",
  )
  expect(state.sent).toEqual([])
})

test("a name of 101 characters is refused before sending", async () => {
  const { user, state } = openCategories(...system)
  await part("Spending")

  await user.click(button("Add Category"))
  await fillIn(user, { name: "a".repeat(101), parent: "Food" })
  await user.click(button("Save"))

  await waitFor(() => expect(screen.getByLabelText("Name")).toBeInvalid())
  expect(state.sent).toEqual([])
})

test("the API's refusal is shown in the form, with the field it names", async () => {
  const { user } = openCategories(...system)
  const message = "The parent must be another Category at the top level."
  api.use(
    http.post("/api/categories", () =>
      errorReply(422, "category_too_deep", message, ["parent_id"]),
    ),
  )
  await part("Spending")

  await user.click(button("Add Category"))
  await fillIn(user, { name: "Snacks", parent: "Food" })
  await user.click(button("Save"))

  const dialog = within(screen.getByRole("dialog"))
  expect(await dialog.findByText(message)).toBeInTheDocument()
  expect(screen.getByLabelText("Parent")).toBeInvalid()
  expect(screen.getByLabelText("Name")).toHaveValue("Snacks")
})

test("renames a Category, which stays where it is", async () => {
  const { user, state } = openCategories(...system, hobbies, chess)

  await user.click(await findButton("Edit Chess"))
  expect(screen.getByLabelText("Name")).toHaveValue("Chess")
  expect(screen.getByLabelText("Parent")).toHaveDisplayValue("Hobbies")
  await fillIn(user, { name: "Board games" })
  await user.click(button("Save"))

  await screen.findByText("Board games")
  expect(item("Hobbies").getByText("Board games")).toBeInTheDocument()
  expect(screen.queryByText("Chess")).not.toBeInTheDocument()
  expect(state.sent).toEqual([{ name: "Board games", parent_id: hobbies.id }])
})

test("a Category can move under one of the other kind, and follows it", async () => {
  const { user, state } = openCategories(...system, hobbies)

  await user.click(await findButton("Edit Hobbies"))
  expect(screen.getByLabelText("Parent")).toHaveDisplayValue(
    "No parent, for spending",
  )
  // Without a parent it keeps its kind, so "for income" isn't offered. Nor is Hobbies itself.
  expect(parents()).toEqual(["No parent, for spending", "Food", "Salary"])
  await fillIn(user, { parent: "Salary" })
  await user.click(button("Save"))

  expect(await (await part("Income")).findByText("Hobbies")).toBeInTheDocument()
  expect(item("Salary").getByText("Hobbies")).toBeInTheDocument()
  expect(state.sent).toEqual([{ name: "Hobbies", parent_id: salary.id }])
})

test("a child can move to the top level", async () => {
  const { user, state } = openCategories(...system, hobbies, chess)

  await user.click(await findButton("Edit Chess"))
  await fillIn(user, { parent: "No parent, for spending" })
  await user.click(button("Save"))

  await waitFor(() =>
    expect(item("Hobbies").queryByText("Chess")).not.toBeInTheDocument(),
  )
  expect(screen.getByText("Chess")).toBeInTheDocument()
  expect(state.sent).toEqual([{ name: "Chess", parent_id: null }])
})

test("deletes a Category only after asking", async () => {
  const { user, state } = openCategories(...system, hobbies)
  const remove = await findButton("Delete Hobbies")

  await user.click(remove)
  const question = screen.getByRole("alertdialog", { name: "Delete Hobbies?" })
  expect(question).toHaveTextContent(
    "Its Transactions stay, without a Category. This can't be undone.",
  )
  await user.click(within(question).getByRole("button", { name: "Cancel" }))
  await waitFor(() => expect(question).not.toBeInTheDocument())
  expect(state.categories).toHaveLength(4)

  await user.click(remove)
  await user.click(button("Delete"))

  await waitFor(() => expect(screen.queryByText("Hobbies")).toBeNull())
  expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument()
  expect(state.categories).toEqual(system)
})

test("the question stays open until the API answers, and shows a refusal", async () => {
  const { user } = openCategories(...system, hobbies, chess)
  const message = "Move or delete this Category's children first."
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  api.use(
    http.delete("/api/categories/:id", async () => {
      await waiting
      return errorReply(409, "category_has_children", message)
    }),
  )

  await user.click(await findButton("Delete Hobbies"))
  await user.click(button("Delete"))
  await waitFor(() => expect(button("Delete")).toBeDisabled())
  await user.keyboard("{Escape}")
  answer()

  expect(await screen.findByText(message)).toBeInTheDocument()
  await user.click(button("Cancel"))
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull())
  expect(screen.getByText("Hobbies")).toBeVisible()
})

test("the form closes only once the new list has arrived", async () => {
  const { user, state } = openCategories(...system, hobbies)
  await user.click(await findButton("Edit Hobbies"))
  api.use(
    http.get("/api/categories", async () => {
      await delay(50)
      return HttpResponse.json(state.categories)
    }),
  )

  await fillIn(user, { name: "Games" })
  await user.click(button("Save"))
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())

  expect(screen.getByText("Games")).toBeVisible()
})
