"""Stage 1 starter tests for Person 2 (classguard/accounts.py).

Covers the core security rules from SOFTWARE-TODO-LIST.md:
- Wrong role (403)
- Wrong school (404)
- Expired invite (400/410)
- Already-used invite (400/409)
- Pending school cannot access alerts (403)
"""
import pytest


@pytest.mark.skip(reason="Enable after classguard/accounts.py and Person 1 tables are merged")
def test_wrong_role_cannot_approve_school(client_as):
    """Only operator can approve or reject a school."""
    for role in ("teacher", "principal"):
        client = client_as(role)
        res = client.put("/api/schools/2/status", json={"status": "active"})
        assert res.status_code == 403


@pytest.mark.skip(reason="Enable after classguard/accounts.py and Person 1 tables are merged")
def test_wrong_role_cannot_create_invite(client_as):
    """Only principal can invite teachers."""
    for role in ("teacher", "operator"):
        client = client_as(role)
        res = client.post("/api/invites", json={"email": "new@school.edu.example"})
        assert res.status_code == 403


@pytest.mark.skip(reason="Enable after classguard/accounts.py and Person 1 tables are merged")
def test_wrong_school_returns_404(client_as):
    """Principal of School A must get 404 when modifying School B's building or room."""
    client = client_as("principal", school_id=1)
    assert client.put("/api/buildings/999", json={"name": "Stolen"}).status_code == 404
    assert client.put("/api/rooms/999", json={"building_id": 999, "name": "Stolen", "floor": "1"}).status_code == 404
    assert client.delete("/api/invites/999").status_code == 404


@pytest.mark.skip(reason="Enable after classguard/accounts.py and Person 1 tables are merged")
def test_expired_invite_rejected(client, expired_invite_token):
    """Expired invite token must be rejected when accepting."""
    res = client.post("/api/invites/accept", json={
        "token": expired_invite_token,
        "username": "late_teacher",
        "full_name": "Late Teacher",
        "password": "example-password-123",
        "building_name": "Block A",
        "room_name": "Room 101",
        "floor": "1",
    })
    assert res.status_code in (400, 410)


@pytest.mark.skip(reason="Enable after classguard/accounts.py and Person 1 tables are merged")
def test_used_invite_rejected(client, used_invite_token):
    """Already-used invite token must be rejected on second use."""
    res = client.post("/api/invites/accept", json={
        "token": used_invite_token,
        "username": "duplicate_teacher",
        "full_name": "Duplicate Teacher",
        "password": "example-password-123",
        "building_name": "Block A",
        "room_name": "Room 101",
        "floor": "1",
    })
    assert res.status_code in (400, 409)


@pytest.mark.skip(reason="Enable after classguard/accounts.py and Person 1 tables are merged")
def test_pending_school_cannot_view_alerts(client_as):
    """Newly registered school starts pending and cannot see alerts."""
    client = client_as("principal", school_status="pending")
    res = client.get("/api/incidents")
    assert res.status_code == 403
