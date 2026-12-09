# ADR 0003: Authenticate with opaque server-side sessions

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

EvalForge needs email and password login for a browser SPA. Options considered: JWT access and refresh tokens, the fastapi-users library, a managed provider (Clerk, Auth0), or our own server-side sessions. fastapi-users is in maintenance mode (security fixes only, no new features). A managed provider would hide the security work this project is meant to demonstrate.

## Decision

On login, generate a 256-bit random token, store only its SHA-256 hash in a `sessions` table, and send the token in a cookie marked `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/api`. Passwords are hashed with Argon2id. Sessions have a 7-day absolute expiry and a 24-hour idle timeout. Logout sets `revoked_at`.

## Consequences

- Easier: instant revocation; JavaScript can never read the token; a stolen database does not reveal usable tokens.
- Harder: one database lookup per request (negligible at this scale). We own the auth code, so every rule needs a test.
- Why not JWTs: revoking them needs a denylist, which is a session table by another name.
- CSRF is mitigated by SameSite=Lax plus a required custom header and an Origin check on state-changing requests.
- Scope is kept small: no OAuth and no email password reset in the MVP.
