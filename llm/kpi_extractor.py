import json
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from config.settings import settings

load_dotenv()
client = genai.Client(api_key=settings.GEMINI_API_KEY)

def _generate_with_retry(contents: str, config: types.GenerateContentConfig) -> str:
    models_to_try = [settings.GEMINI_MODEL, "gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
    last_error = None

    for model_name in models_to_try:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
                return response.text
            except Exception as e:
                last_error = e
                if "503" in str(e) or "UNAVAILABLE" in str(e):
                    time.sleep(2 * (attempt + 1))  # Wait 2s, 4s, 6s before retrying
                    continue
                break  # Move to fallback model on 404/other errors
    raise last_error

def extract_financial_kpis(document_text: str) -> dict:
    context_slice = document_text[:50000]

    prompt = f"""
    You are a senior financial analyst. Extract key investor metrics from the annual/quarterly report text below.
    Return ONLY a valid JSON object with these exact keys:
    - "company_name": string (or "Unknown")
    - "fiscal_period": string (e.g., "FY 2025" or "Q3 2025")
    - "revenue": string (with currency/units, or "Not disclosed")
    - "net_income": string (with currency/units, or "Not disclosed")
    - "ebitda": string (with currency/units, or "Not disclosed")
    - "eps": string (or "Not disclosed")
    - "key_risks": string (2-3 concise bullet points separated by semicolons)
    - "executive_summary": string (3-sentence investor summary)

    Report Text:
    {context_slice}
    """

    raw_text = _generate_with_retry(
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )
    return json.loads(raw_text)