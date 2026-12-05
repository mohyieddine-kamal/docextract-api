from pathlib import Path

from fastapi.testclient import TestClient

from main import app
from services.extraction import ExtractionError

API_KEY = "test-api-key"  # set in conftest.py
HEADERS = {"x-api-key": API_KEY}
TEST_PDF = Path(__file__).parent / "test.pdf"


def upload(client, headers=HEADERS, content_type="application/pdf", data=None):
    content = data if data is not None else TEST_PDF.read_bytes()
    return client.post("/extractions", headers=headers, files={"file": ("test.pdf", content, content_type)})


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_create_get_list_delete(fake_gemini):
    with TestClient(app) as client:
        created = upload(client)
        assert created.status_code == 201
        data = created.json()
        assert data["status"] == "completed"
        assert data["extracted_data"] == {"document_type": "test", "pages": 1}

        extraction_id = data["id"]
        assert client.get(f"/extractions/{extraction_id}", headers=HEADERS).status_code == 200

        listing = client.get("/extractions?page=1&page_size=5", headers=HEADERS).json()
        assert listing["items"][0]["id"] == extraction_id

        assert client.delete(f"/extractions/{extraction_id}", headers=HEADERS).status_code == 204
        assert client.get(f"/extractions/{extraction_id}", headers=HEADERS).status_code == 404


def test_failed_extraction_is_stored(monkeypatch):
    from routers import extractions

    def failing_extract(file_bytes, content_type):
        raise ExtractionError("The AI service failed: TimeoutError")

    monkeypatch.setattr(extractions, "extract", failing_extract)
    with TestClient(app) as client:
        response = upload(client)
    assert response.status_code == 201
    assert response.json()["status"] == "failed"
    assert "TimeoutError" in response.json()["error_message"]


def test_unsupported_file_type():
    with TestClient(app) as client:
        response = upload(client, content_type="text/plain", data=b"hello")
    assert response.status_code == 415


def test_empty_file():
    with TestClient(app) as client:
        response = upload(client, data=b"")
    assert response.status_code == 400


def test_missing_api_key():
    with TestClient(app) as client:
        response = upload(client, headers={})
    assert response.status_code == 422


def test_wrong_api_key():
    with TestClient(app) as client:
        response = upload(client, headers={"x-api-key": "wrong-key"})
    assert response.status_code == 401


def test_root_redirects_to_docs():
    with TestClient(app) as client:
        response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/docs"
