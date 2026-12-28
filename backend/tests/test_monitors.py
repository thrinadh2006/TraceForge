def create_monitor(client, headers, name="Payment API"):

    response = client.post(
        "/api/v1/monitors/",
        headers=headers,
        json={
            "name": name,
            "url": "https://example.com",
            "interval_seconds": 60
        }
    )

    return response


def test_create_monitor(client, create_user_token):

    headers = create_user_token("usera@example.com")

    response = create_monitor(
        client,
        headers
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Payment API"

    assert data["user_id"] is not None

    assert data["status"] == "pending"


def test_list_user_monitors(client, create_user_token):

    headers = create_user_token("usera@example.com")

    create_monitor(client, headers, "Payment API")

    create_monitor(client, headers, "Login API")

    response = client.get(
        "/api/v1/monitors/",
        headers=headers
    )

    assert response.status_code == 200

    monitors = response.json()

    assert len(monitors) == 2


def test_user_cannot_see_other_users_monitors(
    client,
    create_user_token
):

    user_a = create_user_token("usera@example.com")

    user_b = create_user_token("userb@example.com")

    create_response = create_monitor(
        client,
        user_a
    )

    assert create_response.status_code == 201

    response = client.get(
        "/api/v1/monitors/",
        headers=user_b
    )

    assert response.status_code == 200

    assert response.json() == []


def test_user_cannot_access_other_users_monitor(
    client,
    create_user_token
):

    user_a = create_user_token("usera@example.com")

    user_b = create_user_token("userb@example.com")

    create_response = create_monitor(
        client,
        user_a
    )

    monitor_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/monitors/{monitor_id}",
        headers=user_b
    )

    assert response.status_code == 404


def test_update_monitor(client, create_user_token):

    headers = create_user_token("usera@example.com")

    create_response = create_monitor(
        client,
        headers
    )

    monitor_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/monitors/{monitor_id}",
        headers=headers,
        json={
            "name": "Updated Payment API"
        }
    )

    assert response.status_code == 200

    assert response.json()["name"] == "Updated Payment API"


def test_delete_monitor(client, create_user_token):

    headers = create_user_token("usera@example.com")

    create_response = create_monitor(
        client,
        headers
    )

    monitor_id = create_response.json()["id"]

    response = client.delete(
        f"/api/v1/monitors/{monitor_id}",
        headers=headers
    )

    assert response.status_code == 204

    get_response = client.get(
        f"/api/v1/monitors/{monitor_id}",
        headers=headers
    )

    assert get_response.status_code == 404


def test_user_cannot_access_other_users_analytics(
    client,
    create_user_token
):

    user_a = create_user_token("usera@example.com")

    user_b = create_user_token("userb@example.com")

    create_response = create_monitor(
        client,
        user_a
    )

    monitor_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/monitors/{monitor_id}/analytics",
        headers=user_b
    )

    assert response.status_code == 404


def test_user_cannot_access_other_users_history(
    client,
    create_user_token
):

    user_a = create_user_token("usera@example.com")

    user_b = create_user_token("userb@example.com")

    create_response = create_monitor(
        client,
        user_a
    )

    monitor_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/monitors/{monitor_id}/history",
        headers=user_b
    )

    assert response.status_code == 404