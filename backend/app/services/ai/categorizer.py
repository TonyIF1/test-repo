"""AI-powered transaction categorization using LLM."""

import json

from openai import AsyncOpenAI

from app.core.config import settings

CATEGORIES = [
    "Office Supplies",
    "Software & SaaS",
    "Travel & Transportation",
    "Meals & Entertainment",
    "Professional Services",
    "Marketing & Advertising",
    "Utilities",
    "Rent & Facilities",
    "Insurance",
    "Payroll",
    "Revenue - Product Sales",
    "Revenue - Services",
    "Revenue - Subscriptions",
    "Bank Fees",
    "Taxes",
    "Equipment",
    "Inventory",
    "Other",
]

SYSTEM_PROMPT = f"""You are an expert accounting AI. Categorize the given transaction into one of these categories:
{json.dumps(CATEGORIES)}

Respond with JSON: {{"category": "...", "confidence": 0.0-1.0, "reasoning": "..."}}
"""


async def categorize_transaction(transaction) -> tuple[str, float, str]:
    """Use an LLM to categorize a transaction. Returns (category, confidence, reasoning)."""
    if not settings.OPENAI_API_KEY:
        # Fallback: rule-based categorization
        return _rule_based_categorize(transaction.description)

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    entries_desc = ", ".join(
        f"{'DR' if e.debit > 0 else 'CR'} ${e.debit or e.credit}" for e in transaction.entries
    )

    response = await client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Transaction: {transaction.description}\nAmount entries: {entries_desc}\nDate: {transaction.date}\nReference: {transaction.reference or 'N/A'}",
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )

    result = json.loads(response.choices[0].message.content)
    return result["category"], result["confidence"], result["reasoning"]


def _rule_based_categorize(description: str) -> tuple[str, float, str]:
    """Simple rule-based fallback when no API key is configured."""
    desc_lower = description.lower()
    rules = [
        (["aws", "azure", "google cloud", "heroku", "saas", "subscription"], "Software & SaaS"),
        (["uber", "lyft", "airline", "hotel", "flight", "taxi"], "Travel & Transportation"),
        (["lunch", "dinner", "restaurant", "coffee", "doordash"], "Meals & Entertainment"),
        (["rent", "lease", "office space"], "Rent & Facilities"),
        (["salary", "payroll", "wages", "bonus"], "Payroll"),
        (["insurance", "policy", "premium"], "Insurance"),
        (["google ads", "facebook ads", "marketing", "campaign"], "Marketing & Advertising"),
        (["electric", "water", "internet", "phone"], "Utilities"),
        (["consulting", "legal", "accounting", "lawyer"], "Professional Services"),
        (["sale", "payment received", "invoice paid", "revenue"], "Revenue - Services"),
        (["bank fee", "wire fee", "service charge"], "Bank Fees"),
        (["tax", "irs", "state tax"], "Taxes"),
    ]
    for keywords, category in rules:
        if any(kw in desc_lower for kw in keywords):
            return category, 0.7, f"Matched keyword rule for '{category}'"
    return "Other", 0.3, "No matching rules found"
