# ADR 0002: Use PostgreSQL as the job queue

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

Evaluation runs make many slow LLM calls that must survive browser closes, API restarts and worker crashes. FastAPI BackgroundTasks run inside the web process and are lost if it restarts. Celery or ARQ would require Redis as an extra service to host, secure and monitor.

## Decision

Store jobs as rows in a `jobs` table. Workers claim jobs with `SELECT ... FOR UPDATE SKIP LOCKED`, hold a time-limited lease (`locked_until`) that they extend while working, and write results in the same database.

## Consequences

- Easier: a job is created in the same transaction as the run it belongs to, so a run can never exist without its jobs. One fewer service to deploy. Job state can be inspected with plain SQL.
- Harder: lower throughput ceiling than Redis-based queues (still far above provider rate limits). We write and test the claim, lease and retry logic ourselves.
- Jobs must be idempotent, because a job whose lease expires may run twice. Generations are unique on (run_target_id, dataset_item_id) to enforce this.
- Revisit if: job volume grows beyond what one Postgres instance handles comfortably.
