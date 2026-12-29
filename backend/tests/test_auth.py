"""Tests for the authentication foundation."""

from sqlalchemy import select

from app.models.user import User


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_checks_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_register_returns_token_user_and_business(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ravi Kumar",
            "email": "Ravi@Example.com",
            "password": "StrongPass123",
            "business_name": "Ravi Mart",
            "business_type": "Retail",
            "location": "Mumbai",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "ravi@example.com"
    assert body["user"]["name"] == "Ravi Kumar"
    assert body["user"]["business"]["business_name"] == "Ravi Mart"
    assert "password_hash" not in body["user"]
    assert "password" not in body["user"]


def test_login_and_me_flow(client, registered_user):
    payload, _ = registered_user

    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["email"] == payload["email"]
    assert me.json()["business"]["business_name"] == payload["business_name"]


def test_logout_revokes_token(client, registered_user):
    payload, data = registered_user
    token = data["access_token"]

    logout = client.post("/api/v1/auth/logout", headers=auth_header(token))
    assert logout.status_code == 200
    assert logout.json()["message"] == "Logged out successfully."

    me = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert me.status_code == 401

    # A fresh login still works after logout.
    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200


def test_duplicate_email_returns_409(client, registered_user):
    payload, _ = registered_user
    response = client.post(
        "/api/v1/auth/register",
        json={**payload, "email": payload["email"].upper()},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "conflict"


def test_wrong_password_returns_401(client, registered_user):
    payload, _ = registered_user
    response = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": "WrongPassword1"},
    )
    assert response.status_code == 401
    assert response.json()["code"] == "authentication_error"


def test_unknown_email_returns_401(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "StrongPass123"},
    )
    assert response.status_code == 401


def test_me_requires_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_me_rejects_invalid_token(client):
    response = client.get("/api/v1/auth/me", headers=auth_header("not-a-real-token"))
    assert response.status_code == 401


def test_register_validates_input(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "A",
            "email": "not-an-email",
            "password": "short",
            "business_name": "X",
        },
    )
    assert response.status_code == 422


def test_password_is_hashed_in_database(client, db_session, registered_user):
    payload, _ = registered_user
    user = db_session.scalar(select(User).where(User.email == payload["email"]))
    assert user is not None
    assert user.password_hash != payload["password"]
    assert user.password_hash.startswith("$2")


def test_users_get_separate_businesses(client, registered_user):
    first_payload, first_data = registered_user

    second = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Neha Shah",
            "email": "neha@example.com",
            "password": "AnotherPass123",
            "business_name": "Neha Boutique",
            "business_type": "Fashion",
            "location": "Surat",
        },
    )
    assert second.status_code == 201
    second_data = second.json()

    first_business = first_data["user"]["business"]["business_id"]
    second_business = second_data["user"]["business"]["business_id"]
    assert first_business != second_business

    me_second = client.get(
        "/api/v1/auth/me", headers=auth_header(second_data["access_token"])
    )
    assert me_second.status_code == 200
    assert me_second.json()["business"]["business_id"] == second_business
    assert me_second.json()["email"] != first_payload["email"]
