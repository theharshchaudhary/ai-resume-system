import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.constants import API_V1_PREFIX

# ─── Test Database ────────────────────────────────────────────────────────────

TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Override database dependency
app.dependency_overrides[get_db] = override_get_db

# ─── Test Client ──────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="session")
def auth_headers(client):
    # Register test user
    client.post(f"{API_V1_PREFIX}/auth/register", json={
        "full_name": "Test User",
        "email": "test@ncit.edu.np",
        "password": "test1234"
    })
    # Login
    response = client.post(f"{API_V1_PREFIX}/auth/login", json={
        "email": "test@ncit.edu.np",
        "password": "test1234"
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="session")
def sample_pdf_path():
    return "uploads/1_cv.pdf"