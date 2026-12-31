"""Tests for Forgot Password and Reset Password security, tokens, and rate limiting."""

from datetime import timedelta
import hashlib
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.rate_limit import reset_rate_limits
from app.db.base import utc_now
from app.models.user import PasswordResetToken, User


def _register(client: TestClient, email: str, password: str = "OldPass123!") -> None:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Recovery User",
            "password": password,
            "role": "client",
        },
    )
    assert res.status_code == 201, res.text


def test_forgot_password_registered_vs_unregistered_and_full_reset_flow(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    """Covers scenarios 1, 2, 3, 4, 5, 6, 7, 8 end-to-end."""
    reset_rate_limits()
    sent_links: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "app.api.routers.auth.send_password_reset_email",
        lambda to_email, url: sent_links.append((to_email, url)),
    )

    email = "registered@briefready.dev"
    _register(client, email, "OldPass123!")

    # 2. Unregistered email receives generic response, no token created, no email sent
    unreg_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@briefready.dev"},
    )
    assert unreg_res.status_code == 200
    assert "If an account" in unreg_res.json()["message"]
    assert len(sent_links) == 0
    assert db_session.query(PasswordResetToken).count() == 0

    # 1. Registered email receives a reset link and stores hashed token (not raw token)
    reg_res = client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert reg_res.status_code == 200
    assert reg_res.json()["message"] == unreg_res.json()["message"]
    assert len(sent_links) == 1
    assert sent_links[0][0] == email

    raw_token = parse_qs(urlparse(sent_links[0][1]).query)["token"][0]
    token_row = db_session.query(PasswordResetToken).one()
    assert token_row.token_hash == hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    assert token_row.token_hash != raw_token

    # 3a. Invalid token is rejected
    bad_tok = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": "invalid-token-value-123456",
            "new_password": "NewPass123!",
            "confirm_password": "NewPass123!",
        },
    )
    assert bad_tok.status_code == 400

    # 4. Mismatched passwords are rejected
    mismatch = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "NewPass123!",
            "confirm_password": "DifferentPass123!",
        },
    )
    assert mismatch.status_code == 422

    # 5. Correct passwords reset the account and hash the password
    ok_reset = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "NewPass123!",
            "confirm_password": "NewPass123!",
        },
    )
    assert ok_reset.status_code == 200
    assert ok_reset.json()["message"] == "Password reset successfully."

    user = db_session.query(User).filter(User.email == email).one()
    assert user.hashed_password != "NewPass123!"

    # 6. Old password no longer works
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "OldPass123!"},
    )
    assert old_login.status_code == 401

    # 7. New password successfully logs in
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "NewPass123!"},
    )
    assert new_login.status_code == 200
    assert new_login.json()["access_token"]

    # 8. Reset token cannot be reused
    reuse = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "AnotherPass123!",
            "confirm_password": "AnotherPass123!",
        },
    )
    assert reuse.status_code == 400


def test_expired_reset_token_is_rejected(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    """Scenario 3b: expired reset token is rejected."""
    reset_rate_limits()
    sent_links: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "app.api.routers.auth.send_password_reset_email",
        lambda to_email, url: sent_links.append((to_email, url)),
    )

    email = "expired@briefready.dev"
    _register(client, email, "OldPass123!")
    client.post("/api/v1/auth/forgot-password", json={"email": email})
    raw_token = parse_qs(urlparse(sent_links[0][1]).query)["token"][0]

    token_row = db_session.query(PasswordResetToken).one()
    token_row.expires_at = utc_now() - timedelta(minutes=1)
    db_session.commit()

    res = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "NewPass123!",
            "confirm_password": "NewPass123!",
        },
    )
    assert res.status_code == 400
    assert "expired" in res.json()["detail"].lower()


def test_forgot_password_rate_limiting(client: TestClient) -> None:
    """Rate limiter blocks excessive forgot-password requests with HTTP 429."""
    reset_rate_limits()
    for _ in range(5):
        res = client.post("/api/v1/auth/forgot-password", json={"email": "rate@briefready.dev"})
        assert res.status_code == 200
    blocked = client.post("/api/v1/auth/forgot-password", json={"email": "rate@briefready.dev"})
    assert blocked.status_code == 429
