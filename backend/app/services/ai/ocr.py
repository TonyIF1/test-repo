"""AI-powered receipt/document OCR and data extraction."""

import base64
import json

from openai import AsyncOpenAI

from app.core.config import settings

EXTRACTION_PROMPT = """Analyze this receipt/invoice image and extract the following information as JSON:
{
    "vendor_name": "string or null",
    "total_amount": "decimal number or null",
    "currency": "3-letter currency code, default USD",
    "date": "YYYY-MM-DD format or null",
    "category": "expense category (e.g., Office Supplies, Travel, Meals, Software, etc.)",
    "line_items": [{"description": "string", "amount": "decimal"}],
    "raw_text": "full text extracted from the document",
    "confidence": 0.0-1.0
}
Be precise with amounts. If unsure about a field, set it to null."""


async def extract_receipt_data(file_path: str) -> dict:
    """Extract structured data from a receipt image using vision AI."""
    if not settings.OPENAI_API_KEY:
        return {
            "vendor_name": None,
            "total_amount": None,
            "currency": "USD",
            "date": None,
            "category": None,
            "raw_text": "OCR not available: OPENAI_API_KEY not configured",
            "confidence": 0.0,
        }

    with open(file_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")

    # Determine media type
    if file_path.endswith(".png"):
        media_type = "image/png"
    elif file_path.endswith(".pdf"):
        media_type = "application/pdf"
    else:
        media_type = "image/jpeg"

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    response = await client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": EXTRACTION_PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{media_type};base64,{image_data}"},
                    },
                ],
            }
        ],
        response_format={"type": "json_object"},
        max_tokens=1000,
    )

    return json.loads(response.choices[0].message.content)
