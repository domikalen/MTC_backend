from datetime import timedelta

from core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


def test_hash_and_verify_password():
    plain = "StrongP@ssw0rd"
    hashed = hash_password(plain)

    # Hash should not be equal to raw password
    assert hashed != plain
    # Correct password should verify
    assert verify_password(plain, hashed) is True
    # Incorrect password should not verify
    assert verify_password("wrong-password", hashed) is False


def test_create_and_decode_jwt_token():
    subject = "123"
    token = create_access_token(subject)

    decoded = decode_access_token(token)
    assert decoded == subject


def test_jwt_token_with_custom_expiration():
    subject = "user-id-1"
    token = create_access_token(subject, expires_delta=timedelta(minutes=5))

    # Token should be valid immediately after creation
    decoded = decode_access_token(token)
    assert decoded == subject
