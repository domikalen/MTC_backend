import pytest

from core.schemas.users import UserCreate


def test_user_create_accepts_valid_password():
    # This should pass validation
    data = {
        "email": "user@example.com",
        "username": "user1",
        "first_name": "User",
        "last_name": "One",
        "password": "Abcdef1!",
    }
    user = UserCreate(**data)
    assert user.password == data["password"]


@pytest.mark.parametrize(
    "password,expected_message_part",
    [
        ("a1!", "at least 7 characters"),                  # too short
        ("LongButNoDigit!", "at least one digit"),        # no digit
        ("NoSpecial123", "at least one special character"),  # no special char
    ],
)
def test_user_create_rejects_invalid_password(password, expected_message_part):
    data = {
        "email": "user2@example.com",
        "username": "user2",
        "first_name": "User",
        "last_name": "Two",
        "password": password,
    }

    with pytest.raises(ValueError) as exc_info:
        UserCreate(**data)

    # Check that the correct message is part of the error text
    assert expected_message_part in str(exc_info.value)
