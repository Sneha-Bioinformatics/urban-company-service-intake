import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db


# --------------------------------------------------
# Create a separate temporary database for testing
# --------------------------------------------------

@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


# --------------------------------------------------
# Reusable valid request data
# --------------------------------------------------

def sample_request(customer_id="C100001", message="My AC is not cooling"):
    return {
        "customer_id": customer_id,
        "message": message,
        "pin_code": "641001",
    }


# --------------------------------------------------
# 1. Health check
# --------------------------------------------------

def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --------------------------------------------------
# 2. Create a service request
# --------------------------------------------------

def test_create_request(client):
    response = client.post(
        "/requests",
        json=sample_request(),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["customer_id"] == "C100001"
    assert data["message"] == "My AC is not cooling"
    assert data["pin_code"] == "641001"
    assert data["status"] == "open"
    assert data["category"] is None
    assert data["priority"] is None
    assert data["draft_reply"] is None


# --------------------------------------------------
# 3. Reject duplicate requests
# --------------------------------------------------

def test_duplicate_request(client):
    payload = sample_request()

    first_response = client.post("/requests", json=payload)
    second_response = client.post(
        "/requests",
        json={
            **payload,
            "message": "  MY AC IS NOT COOLING  ",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "duplicate_request"


# --------------------------------------------------
# 4. List requests and check pagination
# --------------------------------------------------

def test_list_requests_with_pagination(client):
    for number in range(3):
        response = client.post(
            "/requests",
            json=sample_request(
                customer_id=f"C10000{number + 1}",
                message=f"Service problem number {number + 1}",
            ),
        )
        assert response.status_code == 201

    response = client.get("/requests?limit=2&offset=0")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert len(data["items"]) == 2

    next_page = client.get("/requests?limit=2&offset=2")

    assert next_page.status_code == 200
    assert len(next_page.json()["items"]) == 1


# --------------------------------------------------
# 5. Retrieve one request
# --------------------------------------------------

def test_get_request_by_id(client):
    create_response = client.post(
        "/requests",
        json=sample_request(),
    )

    request_id = create_response.json()["id"]

    response = client.get(f"/requests/{request_id}")

    assert response.status_code == 200
    assert response.json()["id"] == request_id


def test_get_nonexistent_request(client):
    response = client.get("/requests/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "request_not_found"


# --------------------------------------------------
# 6. Update a request
# --------------------------------------------------

def test_update_request(client):
    create_response = client.post(
        "/requests",
        json=sample_request(),
    )

    request_id = create_response.json()["id"]

    response = client.put(
        f"/requests/{request_id}",
        json={
            "status": "in_progress",
            "category": "ac_repair",
            "priority": "urgent",
            "draft_reply": "Our team will contact you shortly.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "in_progress"
    assert data["category"] == "ac_repair"
    assert data["priority"] == "urgent"


# --------------------------------------------------
# 7. Reject reopening a completed request
# --------------------------------------------------

def test_invalid_status_transition(client):
    create_response = client.post(
        "/requests",
        json=sample_request(),
    )

    request_id = create_response.json()["id"]

    complete_response = client.put(
        f"/requests/{request_id}",
        json={"status": "done"},
    )

    assert complete_response.status_code == 200

    reopen_response = client.put(
        f"/requests/{request_id}",
        json={"status": "open"},
    )

    assert reopen_response.status_code == 400
    assert reopen_response.json()["detail"] == "invalid_transition"


# --------------------------------------------------
# 8. AI triage
# --------------------------------------------------

def test_ai_triage(client, monkeypatch):
    def fake_triage(message):
        return {
            "category": "ac_repair",
            "priority": "urgent",
            "draft_reply": "Our team will contact you shortly.",
            "provider": "fake",
        }

    monkeypatch.setattr(
        "app.main.triage_message",
        fake_triage,
    )

    response = client.post(
        "/triage",
        json={"message": "My AC is not cooling. Please help urgently."},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["category"] == "ac_repair"
    assert data["priority"] == "urgent"
    assert data["provider"] == "fake"
    assert len(data["draft_reply"]) > 0


def test_ai_triage_error(client, monkeypatch):
    def failing_triage(message):
        raise RuntimeError("Simulated provider failure")

    monkeypatch.setattr(
        "app.main.triage_message",
        failing_triage,
    )

    response = client.post(
        "/triage",
        json={"message": "My AC is not cooling"},
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "llm_error"


# --------------------------------------------------
# 9. Reject invalid request input
# --------------------------------------------------

def test_invalid_pin_code(client):
    payload = sample_request()
    payload["pin_code"] = "123"

    response = client.post("/requests", json=payload)

    assert response.status_code == 422


def test_invalid_message_length(client):
    payload = sample_request()
    payload["message"] = "Bad"

    response = client.post("/requests", json=payload)

    assert response.status_code == 422
