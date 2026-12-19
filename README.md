# FinTrack

A personal finance tracker that imports bank transactions, categorizes them, tracks budgets and answers questions through an AI assistant.

**Status:** early development. The API runs, but only has a health check so far.

## Planned features

- Accounts, transactions, transfers and nested categories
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

You need [uv](https://docs.astral.sh/uv/) and `make`. uv downloads Python 3.13 and the dependencies on first use.

| Command | Does |
|---|---|
| `make test` | Runs all tests |
| `make lint` | Checks linting, formatting and types |

To start the API, run `uv run fastapi dev` in `backend/`, then open <http://localhost:8000/api/docs>.

## Scripts

`python3 scripts/export_issues.py` copies every issue into a local `issues/` folder as Markdown. It needs the [GitHub CLI](https://cli.github.com), signed in.

## Data

FinTrack is a learning project and uses synthetic data only. Please don't load real bank statements into it.

## License

[MIT](LICENSE)
