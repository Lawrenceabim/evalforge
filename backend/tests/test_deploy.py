import uuid

import pytest
from fastapi.testclient import TestClient

from evalforge.core.config import Settings, asyncpg_url, get_settings
from evalforge.core.crypto import check_keypair, generate_keypair, open_api_key, seal_api_key
from evalforge.main import create_app


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (
            "postgresql://u:p@ep-x.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require",
            "postgresql+asyncpg://u:p@ep-x.eu-central-1.aws.neon.tech/neondb?ssl=require",
        ),
        ("postgres://u:p@host:5432/db", "postgresql+asyncpg://u:p@host:5432/db"),
        (
            "postgresql+asyncpg://u:p@localhost:5432/evalforge",
            "postgresql+asyncpg://u:p@localhost:5432/evalforge",
        ),
    ],
)
def test_any_postgres_url_becomes_an_asyncpg_url(given: str, expected: str) -> None:
    assert asyncpg_url(given) == expected


def test_api_can_run_the_worker_itself() -> None:
    settings = Settings(**{**get_settings().model_dump(), "run_worker": True})
    # Starting and stopping must be clean: the loop starts with the app and ends with it.
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/healthz").status_code == 200


def test_the_worker_inside_the_api_needs_the_private_key() -> None:
    values = {**get_settings().model_dump(), "run_worker": True}
    values["key_encryption_private_key"] = None
    with pytest.raises(SystemExit, match="KEY_ENCRYPTION_PRIVATE_KEY"):
        create_app(Settings(**values))


def _settings(**changes: object) -> Settings:
    return Settings(**{**get_settings().model_dump(), **changes})


def test_a_key_cut_short_stops_the_app_at_startup() -> None:
    private = get_settings().key_encryption_private_key
    assert private is not None
    cut = private.get_secret_value().rstrip("=")[:-1]
    with pytest.raises(SystemExit, match="KEY_ENCRYPTION_PRIVATE_KEY isn't a valid key") as info:
        create_app(_settings(key_encryption_private_key=cut))
    assert cut not in str(info.value)  # never echo a secret into the logs


def test_keys_from_two_different_pairs_are_rejected() -> None:
    _, other_private = generate_keypair()
    with pytest.raises(SystemExit, match="not a pair"):
        create_app(_settings(key_encryption_private_key=other_private))


def test_a_bad_public_key_is_rejected() -> None:
    with pytest.raises(SystemExit, match="KEY_ENCRYPTION_PUBLIC_KEY"):
        create_app(_settings(key_encryption_public_key="not-a-key"))


def test_keys_still_work_when_a_host_drops_the_trailing_equals() -> None:
    public, private = generate_keypair()
    trimmed_public, trimmed_private = public.rstrip("="), f' "{private.rstrip("=")}" '
    check_keypair(trimmed_public, trimmed_private)  # no error
    workspace = uuid.uuid4()
    sealed = seal_api_key(trimmed_public, workspace, "sk-test")
    assert open_api_key(trimmed_private, workspace, sealed) == "sk-test"
