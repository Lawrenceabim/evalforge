"""Sealed-box encryption for provider API keys (see ADR 0004).

The API only has the public key, so it can encrypt keys but never read them.
The worker has the private key, so it is the only place a key is ever decrypted.
"""

import base64
import binascii
import json
import uuid

from nacl.exceptions import CryptoError
from nacl.public import PrivateKey, PublicKey, SealedBox


class KeyDecryptionError(Exception):
    """The ciphertext could not be opened, or belongs to another workspace."""


def generate_keypair() -> tuple[str, str]:
    """Return a new (public, private) keypair, both base64-encoded."""
    private = PrivateKey.generate()
    public_b64 = base64.b64encode(bytes(private.public_key)).decode()
    private_b64 = base64.b64encode(bytes(private)).decode()
    return public_b64, private_b64


def check_keypair(public_key_b64: str, private_key_b64: str | None) -> None:
    """Fail fast on a malformed or mismatched key, e.g. one cut short while copying.

    Raises ValueError with a message that never contains the key itself.
    """
    public = _decode_key("KEY_ENCRYPTION_PUBLIC_KEY", public_key_b64)
    if private_key_b64 is None:
        return
    private = _decode_key("KEY_ENCRYPTION_PRIVATE_KEY", private_key_b64)
    if bytes(PrivateKey(private).public_key) != public:
        raise ValueError(
            "KEY_ENCRYPTION_PUBLIC_KEY and KEY_ENCRYPTION_PRIVATE_KEY are not a pair. "
            "Generate a new pair and set both."
        )


def _b64key(value: str) -> bytes:
    """Decode a base64 key, forgiving what hosts do to env values: surrounding spaces or
    quotes, and a trailing '=' that some .env importers drop."""
    value = value.strip().strip("\"'")
    return base64.b64decode(value + "=" * (-len(value) % 4), validate=True)


def _decode_key(name: str, value: str) -> bytes:
    try:
        raw = _b64key(value)
    except (binascii.Error, ValueError):
        raw = b""
    if len(raw) != 32:
        raise ValueError(
            f"{name} isn't a valid key. It should be 44 characters of base64 ending in '='. "
            "Copy the whole value again."
        )
    return raw


def seal_api_key(public_key_b64: str, workspace_id: uuid.UUID, api_key: str) -> bytes:
    payload = json.dumps({"workspace_id": str(workspace_id), "api_key": api_key}).encode()
    return SealedBox(PublicKey(_b64key(public_key_b64))).encrypt(payload)


def open_api_key(private_key_b64: str, workspace_id: uuid.UUID, ciphertext: bytes) -> str:
    box = SealedBox(PrivateKey(_b64key(private_key_b64)))
    try:
        payload = json.loads(box.decrypt(ciphertext))
    except CryptoError as exc:
        raise KeyDecryptionError("The key could not be decrypted.") from exc
    if payload.get("workspace_id") != str(workspace_id):
        raise KeyDecryptionError("The key belongs to a different workspace.")
    return str(payload["api_key"])


if __name__ == "__main__":
    public, private = generate_keypair()
    print(f"KEY_ENCRYPTION_PUBLIC_KEY={public}")
    print(f"KEY_ENCRYPTION_PRIVATE_KEY={private}")
