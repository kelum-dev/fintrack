# FinTrack

[![Checks](https://github.com/kelum-dev/fintrack/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/kelum-dev/fintrack/actions/workflows/checks.yml)

A personal finance tracker that imports bank transactions, categorizes them, tracks budgets and answers questions through an AI assistant.

**Status:** early development. The API works and can be tried in its interactive documentation. The web pages are being built; so far you can sign up, log in, choose your base currency, manage your accounts and categories, and record and find transactions.

## Working now

- Sign-up and login, with each person's data private to them
- Accounts with a current balance, which can be archived
- Nested categories: a built-in set, plus your own
- Transactions that can be filtered by date, account, category, amount and text
- Transfers between your own accounts

## Planned features

- A web page for transfers
- CSV import that skips duplicates but keeps genuine repeat purchases
- Monthly budgets, spending analytics and recurring bill detection
- Categorization by rules first, then a language model running locally
- Monthly written insights based on totals, never on individual transactions
- A read-only MCP server, so an AI assistant can answer questions such as "how much did I spend on food last month?"

## Planned stack

| Part | Technology |
|---|---|
| Backend | Python 3.13, FastAPI, SQLAlchemy, PostgreSQL |
| Frontend | React, TypeScript, Vite |
| AI | Ollama, Model Context Protocol |
| Infrastructure | Docker, GitHub Actions, Terraform, AWS |

## How it is built

Each phase starts with a short requirements document in [docs/prd](docs/prd), which is split into [issues](https://github.com/kelum-dev/fintrack/issues). Each issue is built test-first and merged through a reviewed pull request. Project terms are defined in the [glossary](docs/GLOSSARY.md).

The code is written with [Claude Code](https://claude.com/claude-code), and I review every pull request before merging.

## Development

You need Docker with Compose, [uv](https://docs.astral.sh/uv/), [Node.js](https://nodejs.org) 22.22.2 or newer, and `make`. uv downloads Python 3.13 and the dependencies on first use.

| Command | Does |
|---|---|
| `make up` | Starts PostgreSQL, applies pending migrations and starts the API |
| `make migrate` | Applies pending migrations without starting the API |
| `make test` | Runs all tests, starting PostgreSQL if needed, and reports coverage. Fails if service code is below 70% |
| `make lint` | Checks linting, formatting and types, and that the frontend's types match the API |
| `make api-types` | Generates the frontend's types again, after a change to what the API sends or accepts |

GitHub runs `make lint` and `make test` on every pull request, and both must pass before it can be merged.

After `make up`, open <http://localhost:8000/api/docs>. The API reloads when you edit code in `backend/app/`.

The frontend is started separately for now:

```bash
cd frontend
npm ci
npm run dev
```

Then open <http://localhost:5173>. It passes requests under `/api` on to the API, and the page updates when you edit code in `frontend/src/`.

`docker compose logs -f api` follows the API's output. `docker compose down` stops everything and keeps your data.

The database structure changes only through migrations. After changing a model, run this in `backend/`, then read the generated file before applying it:

```bash
uv run --env-file ../.env alembic revision --autogenerate --rev-id 0002 -m "describe the change"
```

Use the next unused number for `--rev-id`.

Settings are in `.env`, which is created from [.env.example](.env.example) the first time. If another program already uses port 5432, change `POSTGRES_PORT` there.

## Scripts

`python3 scripts/export_issues.py` copies every issue into a local `issues/` folder as Markdown. It needs the [GitHub CLI](https://cli.github.com), signed in.

## Data

FinTrack is a learning project and uses synthetic data only. Please don't load real bank statements into it.

## License

[MIT](LICENSE)
