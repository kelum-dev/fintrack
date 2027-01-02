import { setupServer } from "msw/node"

/**
 * The stand-in for the API. It answers a page's requests with the replies a test prepares.
 * A request that no test prepared for fails like a broken connection, and its address is printed.
 */
export const api = setupServer()
