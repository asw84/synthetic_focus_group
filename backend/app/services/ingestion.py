"""Document ingestion — extract text and entities via LLM."""

import json
from app.llm import call_cheap

EXTRACT_PROMPT = """Analyze this document and extract structured information.

DOCUMENT:
{document_text}

Return a JSON object with these fields:
{{
  "summary": "2-3 sentence summary of the document",
  "main_topic": "primary topic/subject",
  "entities": [
    {{"name": "...", "type": "person|organization|product|event|concept", "role": "..."}}
  ],
  "key_claims": ["claim 1", "claim 2", ...],
  "tone": "official|informal|promotional|neutral|alarming",
  "target_audience": "who this document is aimed at",
  "potential_controversies": ["controversy 1", ...]
}}

Return ONLY valid JSON, no markdown, no explanation."""


async def extract_entities(document_text: str) -> tuple[dict, int]:
    """Extract entities and structure from document text.
    
    Returns (entities_dict, tokens_used).
    """
    # Truncate if too long (keep first ~8000 chars for extraction)
    text = document_text[:8000] if len(document_text) > 8000 else document_text

    response, tokens = await call_cheap(
        prompt=EXTRACT_PROMPT.format(document_text=text),
        system="You are a document analysis expert. Always respond with valid JSON only.",
        temperature=0.2,
    )

    # Parse JSON from response (handle markdown code blocks)
    cleaned = response.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1])

    try:
        entities = json.loads(cleaned)
    except json.JSONDecodeError:
        entities = {
            "summary": "Failed to parse document",
            "main_topic": "unknown",
            "entities": [],
            "key_claims": [],
            "tone": "neutral",
            "target_audience": "general",
            "potential_controversies": [],
            "raw_response": response,
        }

    return entities, tokens


def extract_text_from_file(content: bytes, filename: str) -> str:
    """Extract text from uploaded file (PDF or plain text)."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext == "pdf":
        import fitz  # PyMuPDF
        doc = fitz.open(stream=content, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        return text
    else:
        # Plain text / markdown
        return content.decode("utf-8", errors="replace")
