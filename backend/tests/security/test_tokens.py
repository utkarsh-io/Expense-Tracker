from datetime import timedelta
from uuid import uuid4

import pytest

from app.security.access_tokens import create_access_token, decode_access_token
from app.security.exceptions import InvalidAccessTokenError
from app.security.refresh_tokens import generate_refresh_token, hash_refresh_token


def test_access_token_round_trip() -> None:
    user_id = uuid4()

    token = create_access_token(user_id)

    assert decode_access_token(token) == user_id


def test_rejects_expired_access_token() -> None:
    token = create_access_token(uuid4(), expires_delta=timedelta(seconds=-1))

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(token)


def test_rejects_tampered_access_token() -> None:
    token = create_access_token(uuid4())
    tampered_token = f"{token[:-1]}{'a' if token[-1] != 'a' else 'b'}"

    with pytest.raises(InvalidAccessTokenError):
        decode_access_token(tampered_token)


def test_refresh_tokens_are_random_and_hash_deterministically() -> None:
    first_token = generate_refresh_token()
    second_token = generate_refresh_token()

    assert first_token != second_token
    assert hash_refresh_token(first_token) == hash_refresh_token(first_token)
    assert hash_refresh_token(first_token) != hash_refresh_token(second_token)
    assert len(hash_refresh_token(first_token)) == 64
