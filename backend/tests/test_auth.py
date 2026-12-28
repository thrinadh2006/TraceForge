from app.routes import auth1


def test_user_registration(client):

    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ravi",
            "email": "ravi@example.com",
            "password": "Ravi@12345"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Ravi"
    assert data["email"] == "ravi@example.com"
    assert "id" in data
    assert "password" not in data
    assert "hashed_password" not in data


def test_duplicate_email_registration(client):

    user_data = {
        "name": "Ravi",
        "email": "ravi@example.com",
        "password": "Ravi@12345"
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=user_data
    )

    second_response = client.post(
        "/api/v1/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_user_login(client, create_user_token):

    headers = create_user_token("ravi@example.com")

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "ravi@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_invalid_login(client, create_user_token):

    create_user_token("ravi@example.com")

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "ravi@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_login_rate_limit_applies_to_repeated_account_attempts(
    client,
    monkeypatch,
):

    monkeypatch.setenv("ENVIRONMENT", "development")
    auth1._login_attempts.clear()

    responses = [
        client.post(
            "/api/v1/auth/login",
            data={
                "username": "rate-limited@example.com",
                "password": "WrongPassword123",
            },
        )
        for _ in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [
        401, 401, 401, 401, 401
    ]

    assert responses[5].status_code == 429

    auth1._login_attempts.clear()


def test_current_user_profile(client, create_user_token):

    headers = create_user_token("ravi@example.com")

    response = client.get(
        "/api/v1/auth/me",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ravi@example.com"


def test_protected_endpoint_without_token(client):

    response = client.get(
        "/api/v1/auth/me"
    )

    assert response.status_code == 401


def test_invalid_token(client):

    headers = {
        "Authorization": "Bearer invalid-token"
    }

    response = client.get(
        "/api/v1/auth/me",
        headers=headers
    )

    assert response.status_code == 401


def test_request_id_header(client):

    response = client.get(
        "/api/v1/system/health"
    )

    assert response.status_code == 200
    assert "x-request-id" in response.headers


# JWT REVOCATION TESTS


def test_logout_successfully_revokes_token(
    client,
    create_user_token
):

    headers = create_user_token("logout@example.com")

    # Token works before logout.
    profile_response = client.get(
        "/api/v1/auth/me",
        headers=headers
    )

    assert profile_response.status_code == 200

    # Logout.
    logout_response = client.post(
        "/api/v1/auth/logout",
        headers=headers
    )

    assert logout_response.status_code == 204

    # Same token must no longer work.
    revoked_response = client.get(
        "/api/v1/auth/me",
        headers=headers
    )

    assert revoked_response.status_code == 401


def test_revoked_token_cannot_access_protected_endpoints(
    client,
    create_user_token
):

    headers = create_user_token("revoked@example.com")

    logout_response = client.post(
        "/api/v1/auth/logout",
        headers=headers
    )

    assert logout_response.status_code == 204

    endpoints = [
        "/api/v1/auth/me",
    ]

    for endpoint in endpoints:

        response = client.get(
            endpoint,
            headers=headers
        )

        assert response.status_code == 401


def test_logout_does_not_revoke_other_login_sessions(
    client,
    create_user_token
):

    email = "multiple-sessions@example.com"
    password = "TestPassword123"

    first_session = create_user_token(
        email,
        password=password
    )

    # Create a second independent login session.
    second_login = client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": password
        }
    )

    assert second_login.status_code == 200

    second_session = {
        "Authorization": (
            f"Bearer {second_login.json()['access_token']}"
        )
    }

    # Revoke only the first session.
    logout_response = client.post(
        "/api/v1/auth/logout",
        headers=first_session
    )

    assert logout_response.status_code == 204

    # First session must fail.
    first_response = client.get(
        "/api/v1/auth/me",
        headers=first_session
    )

    assert first_response.status_code == 401

    # Second session must remain valid.
    second_response = client.get(
        "/api/v1/auth/me",
        headers=second_session
    )

    assert second_response.status_code == 200