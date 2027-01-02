import { http, HttpResponse } from "msw"

import type {
  CategoryChanges,
  CategoryReply,
  NewCategory,
} from "@/api/generated"
import { api } from "@/testing/api"

const system = { system: true, parent_id: null }
const own = { system: false, parent_id: null }

export const food: CategoryReply = {
  ...system,
  id: 1,
  name: "Food",
  kind: "spending",
}
export const groceries: CategoryReply = {
  ...food,
  id: 2,
  name: "Groceries",
  parent_id: food.id,
}
export const salary: CategoryReply = {
  ...system,
  id: 3,
  name: "Salary",
  kind: "income",
}
export const hobbies: CategoryReply = {
  ...own,
  id: 10,
  name: "Hobbies",
  kind: "spending",
}
export const chess: CategoryReply = {
  ...hobbies,
  id: 11,
  name: "Chess",
  parent_id: hobbies.id,
}

/**
 * Stands in for the Categories routes, starting with these Categories. As in the API, a child
 * follows its parent's kind. What it returns holds the Categories as they are now, and the body of
 * every change that was sent.
 */
export function standInForCategories(...categories: CategoryReply[]) {
  const state = { categories, sent: [] as unknown[] }
  const find = (id: unknown) =>
    state.categories.find((category) => category.id === Number(id))
  api.use(
    http.get("/api/categories", () => HttpResponse.json(state.categories)),
    http.post<never, NewCategory>("/api/categories", async ({ request }) => {
      const body = await request.json()
      state.sent.push(body)
      const category: CategoryReply = {
        id: 100 + state.categories.length,
        name: body.name,
        parent_id: body.parent_id ?? null,
        kind: find(body.parent_id)?.kind ?? body.kind!,
        system: false,
      }
      state.categories = [...state.categories, category]
      return HttpResponse.json(category, { status: 201 })
    }),
    http.patch<{ id: string }, CategoryChanges>(
      "/api/categories/:id",
      async ({ request, params }) => {
        const body = await request.json()
        state.sent.push(body)
        const before = find(params.id)!
        const after = { ...before, ...body } as CategoryReply
        after.kind = find(after.parent_id)?.kind ?? before.kind
        state.categories = state.categories.map((category) =>
          category === before ? after : category,
        )
        return HttpResponse.json(after)
      },
    ),
    http.delete("/api/categories/:id", ({ params }) => {
      const gone = find(params.id)
      state.categories = state.categories.filter(
        (category) => category !== gone,
      )
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return state
}
