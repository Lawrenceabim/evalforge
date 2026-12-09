# ADR 0004: Encrypt provider API keys with sealed boxes

- **Status:** Accepted
- **Date:** 2026-12-09

## Context

Users bring their own provider API keys. These keys can spend real money, so they must be encrypted at rest. With a single symmetric key, the internet-facing API would need that key to encrypt, which means an API compromise could decrypt every stored key.

## Decision

Use libsodium sealed boxes (PyNaCl, X25519). The API holds only the public key and can encrypt but not decrypt. The worker, which accepts no inbound connections, holds the private key and decrypts a key only at the moment of a provider call. The encrypted payload includes the workspace_id, which the worker verifies, so a ciphertext copied to another row is useless. Each row stores `enc_key_version` for rotation.

## Consequences

- Easier: a compromised API or a leaked database dump does not expose provider keys.
- Harder: one extra dependency and two secrets to manage. The "Test key" check must run as a worker job, not in the API.
- The API returns only the last four characters of a key; logs redact key-shaped strings; a test asserts keys never appear in responses or logs.
- Upgrade path: envelope encryption with a cloud KMS if EvalForge ever hosts real teams.
