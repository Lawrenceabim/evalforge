# ADR 0001: Build EvalForge as a modular monolith

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

EvalForge has distinct domains (auth, datasets, experiments, scoring, reviews, reports) and slow background work (LLM calls). It is built by one developer at 10–15 hours a week and must run cheaply on hosted platforms. Expected load is small: about 10 concurrent runs and up to 1,000 items per dataset.

## Decision

Build one Python codebase deployed as two processes: a FastAPI API and a background worker. Both share one PostgreSQL database. Code is organised into feature modules with explicit boundaries: a module may call another module's service, never its models directly.

## Consequences

- Easier: one repository, one deployment pipeline, no network calls or distributed transactions between domains, simple local setup.
- Harder: the API and the worker cannot be scaled or deployed fully independently; module boundaries rely on discipline and review rather than network separation.
- Revisit if: one domain needs a different runtime or scaling profile, or the team grows beyond a few developers.
