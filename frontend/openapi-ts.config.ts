import { defineConfig } from "@hey-api/openapi-ts"

// Writes the types and one function per route into src/api/generated. `make api-types` runs it.
export default defineConfig({
  input: "openapi.json",
  output: "src/api/generated",
  plugins: [
    // Requests go to the address the page came from. Without this line, the generator guesses an
    // address from the name of the input file.
    { name: "@hey-api/client-fetch", baseUrl: false },
    "@hey-api/typescript",
    "@hey-api/sdk",
  ],
})
