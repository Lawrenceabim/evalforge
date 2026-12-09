from evalforge.auth.security import hash_password, hash_token, new_session_token, verify_password


def test_password_round_trip() -> None:
    hashed = hash_password("correct horse battery staple")
    assert hashed.startswith("$argon2id$")
    assert verify_password("correct horse battery staple", hashed)
    assert not verify_password("wrong password", hashed)


def test_session_tokens_are_unique_and_hash_to_64_hex_chars() -> None:
    a, b = new_session_token(), new_session_token()
    assert a != b
    assert len(hash_token(a)) == 64
    assert hash_token(a) == hash_token(a)
