import uuid

import pytest

from evalforge.core.crypto import (
    KeyDecryptionError,
    generate_keypair,
    open_api_key,
    seal_api_key,
)

WORKSPACE = uuid.uuid4()


def test_round_trip_and_ciphertext_hides_the_key() -> None:
    public, private = generate_keypair()
    sealed = seal_api_key(public, WORKSPACE, "sk-test-123")
    assert b"sk-test-123" not in sealed
    assert open_api_key(private, WORKSPACE, sealed) == "sk-test-123"


def test_key_copied_to_another_workspace_is_rejected() -> None:
    public, private = generate_keypair()
    sealed = seal_api_key(public, WORKSPACE, "sk-test-123")
    with pytest.raises(KeyDecryptionError):
        open_api_key(private, uuid.uuid4(), sealed)


def test_wrong_private_key_cannot_decrypt() -> None:
    public, _ = generate_keypair()
    _, other_private = generate_keypair()
    sealed = seal_api_key(public, WORKSPACE, "sk-test-123")
    with pytest.raises(KeyDecryptionError):
        open_api_key(other_private, WORKSPACE, sealed)


def test_sealing_is_randomised() -> None:
    public, _ = generate_keypair()
    assert seal_api_key(public, WORKSPACE, "k") != seal_api_key(public, WORKSPACE, "k")
