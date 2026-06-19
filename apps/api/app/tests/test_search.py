import pytest
from models import Link, User

@pytest.fixture
def search_setup(db_session):
    # Create two users
    user1 = User(principal_id="user1", email="user1@test.com", api_key="key1")
    user2 = User(principal_id="user2", email="user2@test.com", api_key="key2")
    db_session.add_all([user1, user2])
    db_session.commit()

    # User 1 has a link with tag 'secret'
    link1 = Link(original_url="http://user1.com", short_code="u1", owner_id=user1.id, tags_raw="secret")
    # User 2 has a link with tag 'public'
    link2 = Link(original_url="http://user2.com", short_code="u2", owner_id=user2.id, tags_raw="public")
    # User 2 has a link with tag 'secret' (This is the leak vector!)
    link3 = Link(original_url="http://user2-secret.com", short_code="u2s", owner_id=user2.id, tags_raw="secret")
    db_session.add_all([link1, link2, link3])
    
    # Add 15 more links for user 1 to test pagination
    for i in range(15):
        db_session.add(Link(original_url=f"http://page.com/{i}", short_code=f"p{i}", owner_id=user1.id, tags_raw="page"))
        
    db_session.commit()
    return user1

def test_search_isolation(client, search_setup):
    """Verify that searching by tag does not return links owned by other users."""
    user1 = search_setup
    response = client.get("/links/admin/?q=secret", headers={"x-api-key": user1.api_key})
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["short_code"] == "u1"

def test_pagination_boundaries(client, search_setup):
    """Verify limit and page parameters work correctly without off-by-one errors."""
    user1 = search_setup
    # User 1 has 16 links total. page=2, limit=10 should return exactly 6 links.
    response = client.get("/links/admin/?limit=10&page=2", headers={"x-api-key": user1.api_key})
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 6
