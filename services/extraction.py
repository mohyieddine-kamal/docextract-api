import json
import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

PROMPT = """You are a document data extraction system.

Read the attached document and extract ONLY the information that is actually present in it.

Strict rules:
- Never invent information. If a field is not in the document, do not add it, or set it to null.
- Answer ONLY with a valid JSON object, with no text before or after and no markdown fences.
- First identify the type of document (invoice, ID card, certificate, receipt, etc.) in a "document_type" field.
- Structure the other fields from what is really in the document (for example name, date, amount, reference number), with clear English snake_case field names.
"""


class ExtractionError(Exception):
    pass


@lru_cache(maxsize=1)
def get_client() -> genai.Client:
    # Created on first use, so the API starts (and /health works) even without a key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ExtractionError("GEMINI_API_KEY is not configured")
    return genai.Client(api_key=api_key)


def extract(file_bytes: bytes, content_type: str) -> dict:
    document = types.Part.from_bytes(data=file_bytes, mime_type=content_type)
    try:
        response = get_client().models.generate_content(
            model=GEMINI_MODEL,
            contents=[PROMPT, document],
            config={"response_mime_type": "application/json"},
        )
        data = json.loads(response.text)
    except ExtractionError:
        raise
    except json.JSONDecodeError:
        raise ExtractionError("The model did not return valid JSON")
    except Exception as error:
        raise ExtractionError(f"The AI service failed: {type(error).__name__}")

    if not isinstance(data, dict):
        raise ExtractionError("The model did not return a JSON object")
    return data
