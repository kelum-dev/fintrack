# Phase 3 PRD: Frontend

**Status:** approved when its pull request is merged

## Problem

FinTrack can only be used through `/api/docs`. That means knowing what a request looks like, finding `id` numbers by hand and typing minus signs. It is not something a person would use to keep track of money.

## Outcome

In a web browser, a person can do everything the API does:

- sign up, log in and log out
- manage their Accounts and Categories, and see each Account's balance
- record, correct, find and delete Transactions and Transfers
- choose their base currency, while it can still change

## Requirements

### Pages

1. The pages are Sign up, Log in, Accounts, Transactions, Categories and Settings. Transfers have no page of their own.
2. After signing up, a User sees Accounts. After logging in, they see the page they asked for, or Accounts if they opened Log in directly.
3. Every page except Sign up and Log in needs a login, and sends anyone without one to Log in. An unknown address shows a "page not found" page.
4. An expired login is treated the same way, so after logging in the User returns to the page they were on. Anything unsaved in a form is lost.

### How pages behave

5. Adding and editing happen in a dialog over the list.
6. Every delete asks for confirmation. There is no undo.
7. After a change, the lists and balances on screen show the new values without reloading the page.
8. A page says when it is loading, when there is nothing to show, and when something went wrong. An unexpected error shows its request number.
9. A form checks its input before sending it, and says next to each field what is wrong. An error from the API is shown with its message, and the fields it names are marked.

### Sign up, Log in, Settings

10. Sign up asks for an email, a password and a base currency. When sign-up is turned off, the page shows the API's message saying so.
11. Settings shows the User's email and base currency. The currency can be changed until they have an Account; after that the page says why it can't.

### Accounts

12. The page lists each Account's name, type and current balance.
13. A User can add, edit, archive, restore and delete Accounts. One with Transactions can't be deleted, and the page offers archiving instead. For the opening balance, the User chooses **I have this** or **I owe this** and types the amount without a minus sign.
14. Archived Accounts are hidden unless "Show archived" is chosen.
15. Choosing an Account opens Transactions filtered to it.

### Categories

16. The page shows Categories in their two levels, spending and income apart.
17. A User can add, rename, move and delete their own Categories. System Categories show no such actions.

### Transactions and Transfers

18. The list shows the newest first, 50 to a page, with page numbers and the total count. Each row shows the date, description, Merchant, Account, Category and amount.
19. The list can be filtered by date range, Account, Category, amount range and text. Filters can be combined.
20. The filters and page number are part of the page's address, so reloading or going back keeps them.
21. A User can add, edit and delete Transactions.
22. In the form, the User chooses **Money out** or **Money in** and types a positive amount. Money out is chosen at first. The amount range filter uses signed amounts, as the API does.
23. A User can add a Transfer from this page. Editing or deleting either of its two rows acts on the whole Transfer.
24. Archived Accounts can't be chosen for a new Transaction or Transfer.

### Look

25. Designed for a computer screen, and still usable on a phone.
26. Built with shadcn/ui and Tailwind CSS, in light mode, with a calm and plain design. The interface is in English.
27. Dates look like `1 Jan 2027`. Amounts look like `LKR 1,250.00`, or `-LKR 4.00` when negative, in the User's base currency.
28. Every action works with the keyboard, and every field has a label.

### Amounts and types

29. The frontend never does arithmetic with amounts in JavaScript numbers, which are approximate. It sends the exact text the API accepts, and adds only the currency and commas to what it shows. A typed amount may have commas between thousands, as in `1,250.00`, and they are removed before sending. Commas anywhere else, as in `1,25`, are refused.
30. The types for requests and replies are generated from the API's OpenAPI description. Checks fail if they are out of date.

### Running and checking

31. By the end of the phase, `make up` starts the database, the API and the frontend. The app is at `http://localhost:5173`, which passes requests under `/api` on to the API, and edits reload it. This works with a `.env` file made before this phase.
32. Every page is built test-first, with tests that use a stand-in for the API.
33. `make test` and `make lint` cover the frontend as well, and GitHub runs both on every pull request.

## Known limitations

- Pages are tested against a stand-in API. A test of the whole app in a real browser comes in Phase 8.
- Use Chrome or Firefox for local development, because Safari doesn't keep the login cookie from `http://localhost`.
- There is no total across Accounts.
- Search text stays in the browser's history, because it is part of the address.

## Out of scope

- Charts and the dashboard (Phase 6)
- CSV import, budgets and totals of Spending or Income (Phase 4)
- Dark mode and other languages
- Password reset, changing the email or password, and deleting a User
- The production build and its container (Phase 7)

## Order of work

Each issue is one pull request, and each builds on the one before it.

| Step | Issue | Label | Covers |
|---|---|---|---|
| 3.1 | Set up the frontend, its tests and its checks | `chore` | 30, 32, 33, and the address in 31 |
| 3.2 | Sign up, log in and log out | `feature` | 2–4, 10 |
| 3.3 | Manage Accounts | `feature` | 12–14 |
| 3.3 | Change the base currency | `feature` | 11 |
| 3.3 | Organize Categories | `feature` | 16, 17 |
| 3.3 | Record and correct Transactions | `feature` | 18, 21, 22 |
| 3.3 | Filter Transactions | `feature` | 15, 19, 20 |
| 3.3 | Record Transfers | `feature` | 23, 24 |
| 3.4 | Start the frontend with `make up` | `chore` | 31 |

Requirements 1, 5–9 and 25–29 apply to every issue that adds a page, and 24 to every form that chooses an Account.

## Done when

- A new User can sign up, create an Account and add Transactions entirely in the browser.
- Everything under "Outcome" has been tried by hand in a real browser.
- `make test` and `make lint` pass on GitHub with the frontend included.
