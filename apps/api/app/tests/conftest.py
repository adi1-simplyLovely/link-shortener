import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import MagicMock, patch

from main import app
from database import Base, get_db
from models import User
from redis_client import redis_client

# Setup in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_db_schema():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def db_session():
    """Provides a clean database session for each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    """Provides a TestClient with a database override."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture(autouse=True)
def mock_redis():
    """Mocks redis_client methods to prevent needing a real Redis server."""
    with patch.object(redis_client, "get_url", return_value=None), \
         patch.object(redis_client, "set_url", return_value=None), \
         patch.object(redis_client, "delete_url", return_value=None), \
         patch.object(redis_client, "is_rate_limited", return_value=False), \
         patch.object(redis_client, "set_negative_cache", return_value=None):
        yield

@pytest.fixture(autouse=True)
def mock_celery():
    """Mocks Celery task delay method."""
    with patch("worker.record_click_task.delay") as mock:
        yield mock

@pytest.fixture
def test_user(db_session):
    """Creates a default test user."""
    user = User(principal_id="test_user", email="test@example.com", api_key="test_key")
    db_session.add(user)
    db_session.commit()
    return user

@pytest.fixture
def other_user(db_session):
    """Creates a second test user for IDOR testing."""
    user = User(principal_id="other_user", email="other@example.com", api_key="other_key")
    db_session.add(user)
    db_session.commit()
    return user
