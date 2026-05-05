import uuid


def test_signup_login_and_me_flow(isolated_client):
    email = f"flow_{uuid.uuid4().hex[:8]}@example.com"

    signup = isolated_client.post(
        "/auth/signup",
        json={"email": email, "password": "password123", "user_type": "normal"},
    )
    assert signup.status_code == 201

    login = isolated_client.post(
        "/auth/login",
        json={"email": email, "password": "password123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = isolated_client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_signup_rejects_duplicate_email(isolated_client):
    email = f"duplicate_{uuid.uuid4().hex[:8]}@example.com"
    payload = {"email": email, "password": "password123", "user_type": "normal"}

    assert isolated_client.post("/auth/signup", json=payload).status_code == 201
    duplicate = isolated_client.post("/auth/signup", json=payload)

    assert duplicate.status_code == 400
    assert "already exists" in duplicate.json()["detail"]


def test_login_rejects_wrong_password(isolated_client):
    email = f"wrongpass_{uuid.uuid4().hex[:8]}@example.com"
    isolated_client.post(
        "/auth/signup",
        json={"email": email, "password": "password123", "user_type": "normal"},
    )

    response = isolated_client.post(
        "/auth/login",
        json={"email": email, "password": "not-the-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."
