# FinTrack

The language of a personal finance tracker: what users own, what they spend, and how that activity is imported, labelled and summarized.

## Language

### Money

**User**:
A person who owns **Accounts**, **Budgets** and custom **Categories**.
_Avoid_: Customer, member, account (for a person)

**Base currency**:
The single currency in which all of a **User**'s amounts are expressed.
_Avoid_: Default currency, home currency

**Account**:
A place where a **User** holds money, such as a checking or savings account.
_Avoid_: Wallet, bank

**Archived account**:
An **Account** that is no longer in use. It keeps its history but takes no new **Transactions**.
_Avoid_: Closed account, deleted account, inactive account

**Transaction**:
A single movement of money into or out of one **Account** on a given date. Money out is negative and money in is positive.
_Avoid_: Entry, record, payment

**Transfer**:
A pair of linked **Transactions** that moves money between two **Accounts** of the same **User**. It is neither **Spending** nor **Income**.
_Avoid_: Payment, internal transaction

**Spending**:
Money out, less **Refunds** and excluding **Transfers**. A **Transaction** counts here if its **Category** is for spending, or if it is money out with no **Category**.
_Avoid_: Expenses, outflow, debits

**Income**:
Money in, excluding **Refunds** and **Transfers**. A **Transaction** counts here if its **Category** is for income, or if it is money in with no **Category**.
_Avoid_: Earnings, inflow, credits

**Refund**:
Money in under a spending **Category**, which reduces **Spending** there.
_Avoid_: Return, reimbursement, credit

### Organizing

**Category**:
A label describing what a **Transaction** was for, optionally nested one level under a parent **Category**. Each is for either spending or income.
_Avoid_: Tag, type, group

**System category**:
A **Category** available to every **User** by default, which no **User** can change.
_Avoid_: Default category, built-in category

**Merchant**:
The clean, recognizable name of the business behind a **Transaction**, such as "Amazon".
_Avoid_: Vendor, payee, store

**Description**:
The original text a bank attaches to a **Transaction**, such as "AMZN MKTP*2K3".
_Avoid_: Memo, narration, merchant

**Budget**:
The amount a **User** plans to spend in one **Category** in one calendar month.
_Avoid_: Limit, allowance

**Recurring bill**:
**Spending** at the same **Merchant** that repeats on a weekly or monthly pattern.
_Avoid_: Subscription, standing order

### Importing

**Import batch**:
One uploaded file of **Transactions** for one **Account**, together with its outcome.
_Avoid_: Upload, import job

**Duplicate**:
A **Transaction** that was already imported. Two identical purchases on the same day are not **Duplicates**.
_Avoid_: Repeat, copy

**Occurrence number**:
The position of a **Transaction** among otherwise identical ones in the same **Import batch**: 1 for the first, 2 for the second.
_Avoid_: Sequence, index

### Intelligence

**Categorization**:
The assignment of a **Category** to a **Transaction**, by rule, by language model or by the **User**.
_Avoid_: Classification, tagging

**Correction**:
A **User**'s replacement of an assigned **Category**, remembered for later **Categorizations**.
_Avoid_: Override, feedback

**Insight**:
A short written summary of one month of a **User**'s finances, based only on totals.
_Avoid_: Report, tip, advice

### Access

**API token**:
A revocable, read-only credential that lets an AI assistant see a **User**'s data.
_Avoid_: API key, login token

**Demo user**:
A **User** that exists to show the product and has only synthetic data.
_Avoid_: Guest, test user
