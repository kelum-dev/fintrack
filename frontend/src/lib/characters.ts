/** Counts an emoji as one character, as the API does. `length` counts most of them as two. */
export const characters = (text: string) => [...text].length
