import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from config.settings import settings
from vectorstore.faiss_store import vector_store

load_dotenv()
client = genai.Client(api_key=settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY"))

def answer_investor_query(question: str) -> dict:
    matches = vector_store.search(question, top_k=4)
    if not matches:
        return {
            "answer": "No documents have been indexed yet. Please upload an annual report PDF first.",
            "sources": []
        }

    context_blocks = "\n\n---\n\n".join(
        [f"Source: {m['source']}\n{m['text']}" for m in matches]
    )

    system_prompt = (
        "You are an AI Investor Intelligence Analyst. Answer the user's question strictly using "
        "the provided financial report excerpts. Cite specific figures and page numbers when available. "
        "If the answer is not in the context, state that clearly."
    )

    last_error = None
    for model_name in [settings.GEMINI_MODEL, "gemini-3.5-flash-lite"]:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=f"Context:\n{context_blocks}\n\nQuestion: {question}",
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.2,
                    ),
                )
                sources = list({m["source"] for m in matches})
                return {
                    "answer": response.text,
                    "sources": sources
                }
            except Exception as e:
                last_error = e
                if "503" in str(e) or "UNAVAILABLE" in str(e) or "429" in str(e):
                    time.sleep(2 * (attempt + 1))
                    continue
                break

    raise RuntimeError(f"Gemini chat failed: {last_error}")