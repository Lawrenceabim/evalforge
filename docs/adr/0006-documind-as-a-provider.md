# ADR 0006: DocuMind is a provider, and only the operator sets its address

- **Status:** Accepted
- **Date:** 2026-12-28

## Context

EvalForge should be able to score DocuMind, an app that answers questions from documents. DocuMind has an HTTP API with its own API keys. It can run on localhost, on a private network or in public. EvalForge has a live site where anyone can register.

## Decision

- **DocuMind is a third provider** next to Anthropic and OpenAI. It reuses the encrypted key storage, the worker, the scorers and the compare page. The `model` of a run holds `<organisation id>/<knowledge base id>`.
- **The address comes from the server's `DOCUMIND_URL` setting, never from a user.** The worker sends requests from inside the hosting network. If users could type an address, they could make it call internal services that the internet can't reach (server-side request forgery, SSRF). Without the setting, DocuMind can't be picked, and that is how the live site runs.
- **A user only chooses two ids.** The server accepts nothing but two UUIDs, because they become part of the request path. If someone pastes a full address, the browser takes the ids from it and drops the rest.
- **The key goes to one place.** Redirects are not followed, and in production the address must use https.
- **"I don't know" is ordinary text.** A dataset expects it like any other answer, so the scorers did not have to change.

## Consequences

- Easier: a run against DocuMind looks and compares like any other run, and adding it needed no new tables.
- Harder: one EvalForge can only talk to one DocuMind. For the live site, the operator sets `DOCUMIND_URL` once DocuMind has a public address.
- Not possible yet: judging DocuMind's answers with an LLM. That needs a separate choice of judge, since the judge is now the model under test.
