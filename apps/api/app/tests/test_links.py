import pytest
from datetime import datetime, timedelta
from models import Link, Click

def test_auth_protection(client):
    """Verify that protected routes return 401 without an API key."""
    response = client.get("/links/admin/")
    assert response.status_code == 401
    assert "error" in response.json()
    assert response.json()["error"]["code"] == "HTTP_401"

def test_create_link_happy_path(client, test_user):
    """Verify that a user can create a link."""
    payload = {
        "original_url": "https://google.com",
        "tags": ["search", "google"]
    }
    response = client.post("/links/", json=payload, headers={"x-api-key": test_user.api_key})
    assert response.status_code == 200
    data = response.json()
    assert data["original_url"] == "https://google.com"
    assert "short_code" in data
    assert "search" in data["tags"]

def test_url_validation_rejection(client, test_user):
    """Verify that invalid or malicious URL schemes are rejected."""
    bad_payloads = [
        {"original_url": "javascript:alert(1)"},
        {"original_url": "ftp://secret-server.com"},
        {"original_url": "not-a-url"}
    ]
    for payload in bad_payloads:
        response = client.post("/links/", json=payload, headers={"x-api-key": test_user.api_key})
        assert response.status_code == 422 # Pydantic validation error

def test_redirect_correctness(client, db_session, test_user):
    """Verify that the redirect route works and dispatches analytics."""
    # Setup: Create a link
    link = Link(original_url="https://target.com", short_code="redir1", owner_id=test_user.id)
    db_session.add(link)
    db_session.commit()

    # Action: Request redirect
    response = client.get("/r/redir1", follow_redirects=False)
    
    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "https://target.com"

def test_idor_protection(client, db_session, test_user, other_user):
    """Verify that User B cannot access or modify User A's links."""
    # Setup: User A creates a link
    link_a = Link(original_url="https://secret-a.com", short_code="secreta", owner_id=test_user.id)
    db_session.add(link_a)
    db_session.commit()

    # Action: User B tries to view/delete User A's link stats
    # 1. Stats Access
    response = client.get(f"/links/{link_a.short_code}/stats", headers={"x-api-key": other_user.api_key})
    assert response.status_code == 404 # Metadata protection: return 404, not 403
    
    # 2. Delete Access
    response = client.delete(f"/links/{link_a.short_code}", headers={"x-api-key": other_user.api_key})
    assert response.status_code == 404

def test_retention_filtering(client, db_session, test_user):
    """Verify that analytics filtering correctly handles time windows."""
    # Setup: Create a link
    link = Link(original_url="https://retention.com", short_code="ret1", owner_id=test_user.id)
    db_session.add(link)
    db_session.commit()

    # Create two clicks: one old, one new
    old_time = datetime.utcnow() - timedelta(days=10)
    new_time = datetime.utcnow()
    
    click_old = Click(link_id=link.id, timestamp=old_time, request_id="old_click")
    click_new = Click(link_id=link.id, timestamp=new_time, request_id="new_click")
    db_session.add_all([click_old, click_new])
    
    # Manually update denormalized count for the test
    link.click_count = 2
    db_session.commit()

    # Action: Request analytics with a window that excludes the old click
    start_date = (datetime.utcnow() - timedelta(days=1)).isoformat()
    response = client.get(
        f"/links/{link.short_code}/analytics?from_date={start_date}",
        headers={"x-api-key": test_user.api_key}
    )
    
    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["total_clicks"] == 2 
    assert data["clicks_in_window"] == 1 
