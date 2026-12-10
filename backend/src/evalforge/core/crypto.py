"""Sealed-box encryption for provider API keys (see ADR 0004).

The API only has the public key, so it can encrypt keys but never read them.
The worker has the private key, so it is the only place a key is ever decrypted.
"""

import base64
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


def seal_api_key(public_key_b64: str, workspace_id: uuid.UUID, api_key: str) -> bytes:
    payload = json.dumps({"workspace_id": str(workspace_id), "api_key": api_key}).encode()
    return SealedBox(PublicKey(base64.b64decode(public_key_b64))).encrypt(payload)


def open_api_key(private_key_b64: str, workspace_id: uuid.UUID, ciphertext: bytes) -> str:
    box = SealedBox(PrivateKey(base64.b64decode(private_key_b64)))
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
