# 📄 DocExtract API

A REST API that extracts structured data (JSON) from any document (PDF or image) with generative AI (Google Gemini). There are no hard-coded extraction rules per document type: the model detects the type of document and structures its content.

**🔗 Live demo:** https://docextract-api-yzhl.onrender.com/docs

## 🚀 Highlights

- Generic extraction: invoices, certificates, receipts, ID cards, etc.
- Automatic detection of the document type
- Robust error handling: an extraction failure (for example, AI service unavailable) is caught and stored as `failed`, never a crash
- API secured with an API key (`X-API-Key` header)
- Automated tests, containerized, deployed in production

## 🛠️ Stack

FastAPI · PostgreSQL · SQLAlchemy · Pydantic · Google Gemini API · Pytest · Docker · Render

## 📡 Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API status |
| POST | `/extractions` | Upload a document and run the extraction |
| GET | `/extractions` | Paginated list of extractions |
| GET | `/extractions/{id}` | Details of one extraction |
| DELETE | `/extractions/{id}` | Delete an extraction |

```bash
curl -X POST "https://docextract-api-yzhl.onrender.com/extractions" \
  -H "x-api-key: YOUR_API_KEY" \
  -F "file=@document.pdf;type=application/pdf"
```

```json
{
  "status": "completed",
  "extracted_data": {
    "document_type": "receipt",
    "merchant_name": "LIDL",
    "total_amount": 8.11
  }
}
```

## ⚙️ Quick start

```bash
git clone https://github.com/mohyieddine-kamal/docextract-api.git
cd docextract-api
pip install -r requirements.txt
# .env: DATABASE_URL, API_KEY, GEMINI_API_KEY
uvicorn main:app --reload
```

Or with Docker, without installing anything:
```bash
docker compose up --build
```

## ✅ Tests

```bash
python3 -m pytest
```

## ⚠️ Limitations and 🔮 future work

Extraction is subject to the limits of an LLM (hallucinations are possible), so human review is recommended for critical use. Next steps: multi-user API keys, a web interface, and asynchronous processing with a job queue.
