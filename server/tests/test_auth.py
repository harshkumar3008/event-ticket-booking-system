
import pytest


@pytest.mark.asyncio
async def test_register_user_success(client):
    payload = {
        "name": "Alice Tester",
        "email": "alice@example.com",
        "password": "StrongPassword123!"
    }
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["name"] == "Alice Tester"
    assert data["role"] == "user"
    assert "password" not in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email_fails(client):
    payload = {
        "name": "Alice Tester",
        "email": "duplicate@example.com",
        "password": "StrongPassword123!"
    }
    first = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/auth/register", json=payload)
    assert second.status_code == 400
    assert "already registered" in second.json()["detail"].lower()


@pytest.mark.asyncio
async def test_login_success_returns_jwt(client):
    await client.post("/api/auth/register", json={
        "name": "Bob User",
        "email": "bob@example.com",
        "password": "Password123!"
    })

    response = await client.post("/api/auth/login", json={
        "email": "bob@example.com",
        "password": "Password123!"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "bob@example.com"
    assert data["user"]["role"] == "user"


@pytest.mark.asyncio
async def test_login_invalid_credentials_fails(client):
    await client.post("/api/auth/register", json={
        "name": "Charlie User",
        "email": "charlie@example.com",
        "password": "Password123!"
    })

    response = await client.post("/api/auth/login", json={
        "email": "charlie@example.com",
        "password": "WrongPassword!"
    })
    assert response.status_code == 401
