from app.models.user1 import User


def _get_user(db_session, email):
    user = db_session.query(User).filter(User.email == email).one()
    return user


def test_registration_cannot_assign_admin_role(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Escalation Attempt",
            "email": "role-escalation@example.com",
            "password": "SafeTestPassword123",
            "role": "super_admin",
            "is_active": True,
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "user"
    assert response.json()["is_active"] is True
    assert client.get(
        "/api/v1/admin/stats",
        headers={"Authorization": "Bearer invalid"},
    ).status_code == 401


def test_admin_apis_enforce_roles_and_team_monitor_scope(
    client,
    create_user_token,
    db_session,
):
    super_admin_email = "platform-root@example.com"
    owner_email = "team-member@example.com"
    outsider_email = "outside-team@example.com"
    super_headers = create_user_token(super_admin_email)
    member_headers = create_user_token(owner_email)
    outsider_headers = create_user_token(outsider_email)

    super_user = _get_user(db_session, super_admin_email)
    super_user.role = "super_admin"
    db_session.commit()

    assert client.get("/api/v1/admin/stats", headers=super_headers).status_code == 200
    assert client.get("/api/v1/admin/users", headers=member_headers).status_code == 403
    assert client.patch(
        f"/api/v1/admin/users/{_get_user(db_session, owner_email).id}/role",
        headers=member_headers,
        json={"role": "admin"},
    ).status_code == 403

    team_response = client.post(
        "/api/v1/teams/",
        headers=super_headers,
        json={"name": "Shared Operations"},
    )
    assert team_response.status_code == 201
    team_id = team_response.json()["id"]

    add_member_response = client.post(
        f"/api/v1/teams/{team_id}/members",
        headers=super_headers,
        json={"email": owner_email, "role": "member"},
    )
    assert add_member_response.status_code == 201

    member_id = add_member_response.json()["user_id"]
    assert client.get(
        f"/api/v1/teams/{team_id}/members",
        headers=member_headers,
    ).status_code == 200
    role_change = client.patch(
        f"/api/v1/teams/{team_id}/members/{member_id}",
        headers=super_headers,
        json={"role": "admin"},
    )
    assert role_change.status_code == 200
    assert role_change.json()["role"] == "admin"

    monitor_response = client.post(
        "/api/v1/monitors/",
        headers=member_headers,
        json={
            "name": "Shared team endpoint",
            "url": "https://example.com/health",
            "interval_seconds": 60,
            "team_id": team_id,
        },
    )
    assert monitor_response.status_code == 201
    monitor_id = monitor_response.json()["id"]

    assert client.get(f"/api/v1/monitors/{monitor_id}", headers=outsider_headers).status_code == 404
    assert client.patch(
        f"/api/v1/monitors/{monitor_id}",
        headers=outsider_headers,
        json={"name": "Unauthorized edit"},
    ).status_code == 404
    assert client.get("/api/v1/teams/", headers=outsider_headers).json() == []
    assert client.delete(
        f"/api/v1/teams/{team_id}/members/{member_id}",
        headers=outsider_headers,
    ).status_code == 404

    report_response = client.get(
        "/api/v1/reports/health?period_days=7",
        headers=member_headers,
    )
    assert report_response.status_code == 200
    assert report_response.json()["total_monitors"] == 1
    assert report_response.json()["monitors"][0]["monitor_id"] == monitor_id

    csv_response = client.get(
        "/api/v1/reports/health.csv?period_days=7",
        headers=member_headers,
    )
    assert csv_response.status_code == 200
    assert "text/csv" in csv_response.headers["content-type"]
    assert "Shared team endpoint" in csv_response.text

    audit_response = client.get("/api/v1/admin/audit-logs", headers=super_headers)
    assert audit_response.status_code == 200
    assert any(item["action"] == "team.created" for item in audit_response.json())
    assert client.get("/api/v1/admin/audit-logs", headers=member_headers).status_code == 403


def test_super_admin_role_and_account_controls_are_server_enforced(
    client,
    create_user_token,
    db_session,
):
    admin_email = "admin-operator@example.com"
    target_email = "managed-user@example.com"
    admin_headers = create_user_token(admin_email)
    target_headers = create_user_token(target_email)

    admin_user = _get_user(db_session, admin_email)
    admin_user.role = "admin"
    db_session.commit()

    target = _get_user(db_session, target_email)
    role_attempt = client.patch(
        f"/api/v1/admin/users/{target.id}/role",
        headers=admin_headers,
        json={"role": "super_admin"},
    )
    assert role_attempt.status_code == 403

    status_response = client.patch(
        f"/api/v1/admin/users/{target.id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert status_response.status_code == 200
    assert status_response.json()["is_active"] is False
    assert client.get("/api/v1/auth/me", headers=target_headers).status_code == 401
