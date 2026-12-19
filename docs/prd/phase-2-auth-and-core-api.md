# Phase 2 PRD: Auth and core API

**Status:** approved when its pull request is merged

## Problem

The API runs, but nobody can use it. Importing, budgets and insights all need to know who the User is, which Accounts they have, and what they spent. They also need a guarantee that one User can never see another's data.

## Outcome

Through `/api/docs`, a person can:

- sign up, log in and log out
- manage their Accounts and Categories
- record, correct, find and delete Transactions and Transfers

Another User's data behaves as if it doesn't exist. There is still no web page to look at; that arrives in Phase 3.

## Requirements

### Errors and logs

1. Every error has the same shape: a fixed code for programs, a message for people, the request number, and for invalid input, the fields that need fixing. This includes unknown addresses and unexpected errors. The readiness check keeps its own reply.
2. An error never repeats a submitted value or shows internal details. FastAPI's default reply to invalid input does repeat it, which could include a password.
3. Each request writes one log line in JSON: time, method, route, status, duration, request number, and the User's `id` if they are logged in.
4. Logs never contain passwords, cookies, emails, amounts or descriptions. The route is logged as a pattern, such as `/api/accounts/{id}`, because a full address can contain search text. Details of unexpected errors follow the same rule.

### Sign-up and login

5. A User signs up with an email, a password and a base currency, and is then logged in.
6. A password:
   - has 12 to 128 characters
   - is not on a bundled list of common passwords
   - does not contain the part of the email before the `@`, if that part has at least 4 characters
7. Passwords are stored only as Argon2id hashes.
8. Signing up with an email that is already taken returns 409, whatever its upper and lower case.
9. A failed login always says "Incorrect email or password", and does the same amount of work whether or not the email exists.
10. Login sets a signed token in a cookie that scripts can't read (`HttpOnly`), with `Secure` and `SameSite=Lax`. It expires after 12 hours. The token holds only the User's `id` and the expiry time.
11. Logging out removes the cookie. A protected route without a valid login returns 401.
12. A request that changes data is refused with 403 if its `Origin` header names a site that isn't on the allowed list. The list is a setting. Programs that send no `Origin`, such as `curl`, still work.
13. A setting turns sign-up off. Sign-up then returns 403, and login still works.
14. The key that signs tokens is a required setting. The API refuses to start if it is missing or shorter than 32 characters.

### Users

15. The base currency is one of: AUD, CAD, CHF, DKK, EUR, GBP, HKD, INR, LKR, NOK, NZD, SEK, SGD, USD. All have two decimal places.
16. A User can see their own details, and can change their base currency until they have an Account. This replaces the Phase 1 rule, because an opening balance is already an amount in that currency.

### Ownership

17. Asking for, changing or referring to something that belongs to another User gives the same answer as something that doesn't exist: 404.
18. Every feature has tests with two Users that prove this for each of its routes.

### Amounts

19. Amounts are exact decimals with at most two decimal places, and less than one trillion. Anything more precise is refused, not rounded.
20. The API sends and receives amounts as text, such as `"-12.50"`. JavaScript would otherwise turn them into approximate numbers.

### Accounts

21. An Account has a name, a type (checking, savings, credit card or cash) and an opening balance. Names are unique for each User, ignoring case. Money owed is a negative balance.
22. The current balance is the opening balance plus all the Account's Transactions. It is calculated when asked for and never stored.
23. Only an Account without Transactions can be deleted.
24. Any Account can be archived and restored. An archived Account keeps its history, is left out of the normal list, and refuses new Transactions.

### Categories

25. Categories have two levels. Each top-level Category is marked as spending or income, and its children follow it.
26. Every User sees these system Categories, which nobody can change or delete:
    - **Spending:** Housing, Utilities, Food (Groceries, Eating out), Transport, Health, Shopping, Entertainment, Travel, Education, Fees, Other spending
    - **Income:** Salary, Interest, Other income
27. Users can add, rename, move and delete their own Categories, and can place them under a system Category. Two Categories a User can see can't share a name under the same parent, ignoring case.
28. Deleting a Category leaves its Transactions uncategorized. A Category with children can't be deleted.

### Transactions

29. A Transaction has an Account, a date, a signed amount and a description, plus an optional Merchant, Category and note. The amount can't be zero.
30. Future dates are refused. The limit is today's date in the time zone furthest ahead, so nobody is refused their own "today".
31. Users can add, view, correct and permanently delete Transactions.
32. The list shows the newest first, 50 per page by default and 200 at most, with page numbers and a total count.
33. The list can be filtered by date range, Account, Category (including its children), signed amount range, and text in the description or Merchant. Filters can be combined.

### Transfers

34. A User creates a Transfer from two different Accounts of their own, a date, a positive amount and an optional note. Both Transactions are created together, or neither is.
35. A Transfer is corrected or deleted as a whole. Its two Transactions appear in the list but can't be changed separately, and they have no Category.

### Tests

36. Every route has a test for normal use, and every protected route has one for a missing login.
37. `make test` reports coverage, and fails if service code falls below 70%.

## Routes

| Address under `/api` | Does |
|---|---|
| `POST /auth/register`, `/auth/login`, `/auth/logout` | Sign up, log in, log out |
| `GET`, `PATCH /users/me` | Show the logged-in User, change the base currency |
| `/accounts`, `/accounts/{id}` | List, add, view, change (including archive and restore), delete |
| `/categories`, `/categories/{id}` | List, add, change, delete |
| `/transactions`, `/transactions/{id}` | List with filters, add, view, change, delete |
| `/transfers`, `/transfers/{id}` | Add, view, change, delete |

## Known limitations

- There is no email verification or password reset, because the app can't send email. Both are future features.
- A User can't change their password or delete their User yet.
- Logging out removes the cookie but can't cancel a stolen token, which works until it expires.
- Sign-up reveals whether an email is registered.
- Safari doesn't keep `Secure` cookies from `http://localhost`. Use Chrome or Firefox for local development.

## Out of scope

- The frontend (Phase 3)
- CSV import, budgets and totals of Spending or Income (Phase 4)
- Linking two existing Transactions into a Transfer (Phase 4)
- Limiting repeated login attempts and setting security headers (7.1)
- Sorting the Transaction list in other orders

## Order of work

Each issue is one pull request, and each builds on the one before it.

| Step | Issue | Label | Covers |
|---|---|---|---|
| 2.1 | Give errors one shape and log every request | `feature` | 1–4 |
| 2.2 | Sign up, log in and log out | `feature` | 5–11, 13–15, and viewing in 16 |
| 2.2 | Refuse changes requested by other websites | `feature` | 12 |
| 2.3 | Manage Accounts | `feature` | 16, 19–21, 24 |
| 2.4 | Organize Categories | `feature` | 25–27, and children in 28 |
| 2.5 | Record and correct Transactions | `feature` | 22, 23, 28–31, and archived Accounts in 24 |
| 2.5 | Browse and filter Transactions | `feature` | 32, 33 |
| 2.5 | Record Transfers between Accounts | `feature` | 34, 35 |
| 2.5 | Report test coverage | `chore` | 37 |

Requirements 17, 18 and 36 apply to every issue that adds a protected route.

## Done when

- A new User can do everything under "Outcome" through `/api/docs`.
- A second User gets 404 for every Account, Category, Transaction and Transfer of the first.
- A Transfer leaves the sum of both Accounts' balances unchanged.
- The logs of a full run contain no password, email, amount or description.
