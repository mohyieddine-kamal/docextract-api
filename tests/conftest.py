import os

import pytest

# Tests need a PostgreSQL database in DATABASE_URL (see README).
# A fixed API key is used so the tests don't depend on your .env.
os.environ["API_KEY"] = "test-api-key"


@pytest.fixture
def fake_gemini(monkeypatch):
    """Replace the Gemini call so the tests don't use the real API."""
    from routers import extractions

    def fake_extract(file_bytes, content_type):
        return {"document_type": "test", "pages": 1}

    monkeypatch.setattr(extractions, "extract", fake_extract)
