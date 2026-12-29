"""Authentication validation and JWT route protection tests."""

from fastapi.testclient import TestClient


def test_register_and_login_success(client: TestClient) -> None:
    register_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "full_name": "Taylor Dev",
            "password": "SecurePass99!",
            "role": "freelancer",
        },
    )
    assert register_res.status_code == 201
    data = register_res.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "user@example.com"

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "SecurePass99!"},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()


def test_duplicate_email_rejected(client: TestClient) -> None:
    payload = {
        "email": "dup@example.com",
        "full_name": "Dup User",
        "password": "SecurePass99!",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    res = client.post("/api/v1/auth/register", json=payload)
    assert res.status_code == 409


def test_invalid_login_and_protected_route(client: TestClient) -> None:
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401
