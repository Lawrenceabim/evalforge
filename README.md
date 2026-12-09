# EvalForge

✏️ A self-hostable workbench for evaluating LLMs: run the same prompts against different models and see which one is good enough for your task, at what cost and latency.

> **Status:** pre-alpha. The project foundation is being built. Features below are planned, not yet available.

## What it will do

- **Compare models side by side**: run one versioned dataset of prompts against OpenAI, Anthropic and OpenAI-compatible models.
- **Score transparently**: rule-based checks, LLM-as-a-judge with a rubric, and human review. Every score links to the evidence behind it.
- **Treat cost and latency as first-class metrics**: see a cost estimate before each run, and set spend caps.
- **Make runs reproducible**: every run stores an immutable snapshot of its dataset version, prompts, models and scorers.
- **Measure the judge**: report how often the LLM judge agrees with human reviewers.
- **Bring your own key**: provider API keys are encrypted and never exposed.

## Tech stack

| Layer    | Technology                                  |
| -------- | ------------------------------------------- |
| Frontend | React, TypeScript, Tailwind CSS, Vite       |
| Backend  | Python, FastAPI, SQLAlchemy, Alembic        |
| Database | PostgreSQL (also used as the job queue)     |
| Testing  | Pytest, Playwright                          |
| DevOps   | Docker, GitHub Actions, Vercel, Render      |

## Architecture

EvalForge is a modular monolith: a FastAPI API and a background worker built from one codebase, sharing a PostgreSQL database. Architecture decision records will live in [`docs/adr/`](docs/adr/).

## Getting started

Requirements: [Docker](https://docs.docker.com/get-docker/) and [uv](https://docs.astral.sh/uv/). On Windows, develop inside WSL2.

```bash
# start PostgreSQL
docker compose up -d db

# set up the backend
cd backend
cp .env.example .env
uv sync
uv run alembic upgrade head

# run the API
uv run uvicorn evalforge.main:create_app --factory --reload
```

Then open http://localhost:8000/api/docs. Run the tests with `uv run pytest`.

## License

[MIT](LICENSE)
