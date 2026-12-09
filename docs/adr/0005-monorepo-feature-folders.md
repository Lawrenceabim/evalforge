# ADR 0005: One monorepo, organised by feature

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

EvalForge has a Python backend and a React frontend that change together: most features touch the API, the generated TypeScript types and the UI. Code can be grouped by technical layer (models/, routers/, services/) or by feature (datasets/, experiments/).

## Decision

Keep backend, frontend, docs and seed data in one repository. Inside each app, group code by feature. Each backend feature folder contains router.py (HTTP), schemas.py (Pydantic), service.py (business rules) and models.py (SQLAlchemy). Shared code lives in core/ only once a second feature needs it.

## Consequences

- Easier: one pull request and one CI run per feature; everything about one domain is in one folder; module boundaries are visible.
- Harder: the CI file grows to cover both stacks; frontend and backend cannot be versioned separately (not needed here).
- No generic utils/ or shared/ folder at the start, to avoid a dumping ground.
