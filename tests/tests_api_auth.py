import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from core.schemas.users import UserCreate
from crud.users import create_user
from crud.account import create_email_verification_token


@pytest.mark.asyncio
async def test_register_user_creates_user_and_sends_email(
    client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
):
    # We will capture email parameters here instead of sending a real email.
    sent = {}

    def fake_send_verification_email(to_email: str, token: str) -> None:
        # Store values in a shared dict to assert later.
        sent["to"] = to_email
        sent["token"] = token

    # Patch send_verification_email inside the auth API module.
    monkeypatch.setattr(
        "api.api_v1.auth.send_verification_email",
        fake_send_verification_email,
    )

    payload = {
        "email": "api_register@example.com",
        "username": "api_user",
        "first_name": "Api",
        "last_name": "User",
        "password": "Password1!",
    }

    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["email"] == payload["email"]
    assert data["username"] == payload["username"]
    assert data["email_verified"] is False

    # Verify that our fake email sender was called.
    assert sent["to"] == payload["email"]
    assert isinstance(sent["token"], str)
    assert sent["token"]  # non-empty


@pytest.mark.asyncio
async def test_verify_email_get_flow(
    client: AsyncClient,
    db_session: AsyncSession,
):
    # Create a user directly via CRUD and generate a token
    user_in = UserCreate(
        email="verify_api@example.com",
        username="verify_api",
        first_name="Verify",
        last_name="Api",
        password="Password1!",
    )
    user = await create_user(db_session, user_in)

    token_obj = await create_email_verification_token(db_session, user)

    # Call GET /auth/verify-email?token=...
    response = await client.get(
        f"/api/v1/auth/verify-email?token={token_obj.token}"
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True

    # Reload user and ensure email_verified flag is set
    await db_session.refresh(user)
    assert user.email_verified is True


@pytest.mark.asyncio
async def test_login_ok_and_wrong_password(
    client: AsyncClient,
    db_session: AsyncSession,
):
    user_in = UserCreate(
        email="login_api@example.com",
        username="login_api",
        first_name="Login",
        last_name="Api",
        password="Password1!",
    )
    user = await create_user(db_session, user_in)

    # Successful login: OAuth2PasswordRequestForm uses form-encoded body.
    resp_ok = await client.post(
        "/api/v1/auth/login",
        data={"username": user.email, "password": user_in.password},
    )
    assert resp_ok.status_code == 200
    token_data = resp_ok.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"

    # Wrong password -> 401 Unauthorized
    resp_bad = await client.post(
        "/api/v1/auth/login",
        data={"username": user.email, "password": "Wrong123!"},
    )
    assert resp_bad.status_code == 401
