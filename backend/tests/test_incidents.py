from uuid import uuid4

from app.models.incident1 import Incident


def create_monitor(client, headers):

    response = client.post(
        "/api/v1/monitors/",
        headers=headers,
        json={
            "name": "Payment API",
            "url": "https://example.com",
            "interval_seconds": 60
        }
    )

    assert response.status_code == 201

    return response.json()


def test_user_can_list_own_incidents(
    client,
    create_user_token,
    db_session
):

    headers = create_user_token("usera@example.com")

    monitor = create_monitor(client, headers)

    incident = Incident(
        id=str(uuid4()),
        monitor_id=monitor["id"],
        title="Payment API is Down",
        description="HTTP 500",
        status="open",
        failure_count=1
    )

    db_session.add(incident)

    db_session.commit()

    response = client.get(
        "/api/v1/incidents/",
        headers=headers
    )

    assert response.status_code == 200

    incidents = response.json()

    assert len(incidents) == 1

    assert incidents[0]["title"] == "Payment API is Down"


def test_user_cannot_see_other_users_incidents(
    client,
    create_user_token,
    db_session
):

    user_a = create_user_token("usera@example.com")

    user_b = create_user_token("userb@example.com")

    monitor = create_monitor(client, user_a)

    incident = Incident(
        id=str(uuid4()),
        monitor_id=monitor["id"],
        title="Private Incident",
        description="Connection failed",
        status="open",
        failure_count=1
    )

    db_session.add(incident)

    db_session.commit()

    response = client.get(
        "/api/v1/incidents/",
        headers=user_b
    )

    assert response.status_code == 200

    assert response.json() == []


def test_user_cannot_access_other_users_incident(
    client,
    create_user_token,
    db_session
):

    user_a = create_user_token("usera@example.com")

    user_b = create_user_token("userb@example.com")

    monitor = create_monitor(client, user_a)

    incident = Incident(
        id=str(uuid4()),
        monitor_id=monitor["id"],
        title="Private Incident",
        description="Connection failed",
        status="open",
        failure_count=1
    )

    db_session.add(incident)

    db_session.commit()

    incident_id = incident.id

    response = client.get(
        f"/api/v1/incidents/{incident_id}",
        headers=user_b
    )

    assert response.status_code == 404