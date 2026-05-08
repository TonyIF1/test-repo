from typing import Any

import anthropic

from .config import settings

# Reusable system prompt for Shopify store context
SHOPIFY_SYSTEM_PROMPT = """You are an intelligent e-commerce automation assistant integrated with a Shopify store.
Your role is to help automate store operations, generate high-quality content, and provide helpful customer support.
Always be professional, concise, and accurate. When generating product content, be compelling and SEO-friendly.
When handling customer inquiries, be empathetic and solution-focused."""


class ClaudeClient:
    """Thin wrapper around the Anthropic SDK with prompt caching."""

    def __init__(self) -> None:
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def complete(
        self,
        prompt: str,
        system: str = SHOPIFY_SYSTEM_PROMPT,
        max_tokens: int = 1024,
        extra_context: list[dict] | None = None,
    ) -> str:
        """Single-turn completion with optional cached system prompt."""
        messages: list[dict[str, Any]] = []
        if extra_context:
            messages.extend(extra_context)
        messages.append({"role": "user", "content": prompt})

        response = self._client.messages.create(
            model=settings.claude_model,
            max_tokens=max_tokens,
            system=[
                {
                    "type": "text",
                    "text": system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=messages,
        )
        return response.content[0].text

    # ------------------------------------------------------------------
    # Named helpers used by automation workflows
    # ------------------------------------------------------------------

    def generate_product_description(
        self, product_name: str, product_type: str, vendor: str, tags: list[str]
    ) -> str:
        tag_str = ", ".join(tags) if tags else "none"
        prompt = f"""Generate a compelling, SEO-optimized product description in HTML format for:
- Product name: {product_name}
- Type: {product_type}
- Vendor/Brand: {vendor}
- Tags: {tag_str}

Include:
1. An engaging opening sentence
2. 3-5 key benefits as a bullet list (<ul><li>...)
3. A short closing call-to-action sentence

Return only the HTML body content, no <html> or <body> tags."""
        return self.complete(prompt, max_tokens=512)

    def draft_customer_support_reply(
        self,
        customer_name: str,
        order_id: str,
        issue: str,
        order_details: dict,
    ) -> str:
        prompt = f"""Draft a professional, empathetic customer support email reply.

Customer: {customer_name}
Order ID: {order_id}
Issue reported: {issue}
Order details: {order_details}

Guidelines:
- Address the customer by first name
- Acknowledge the issue clearly
- Provide a concrete resolution or next step
- Keep it under 150 words
- Sign off as "Customer Support Team"

Return the email body only (no subject line)."""
        return self.complete(prompt, max_tokens=300)

    def classify_order_risk(self, order: dict) -> dict:
        prompt = f"""Analyze this Shopify order for fraud risk signals and return a JSON object.

Order data:
{order}

Return ONLY valid JSON with this exact schema:
{{
  "risk_level": "low" | "medium" | "high",
  "risk_score": 0-100,
  "flags": ["list of specific risk signals found"],
  "recommendation": "fulfill" | "review" | "cancel",
  "reasoning": "one sentence explanation"
}}"""
        import json
        raw = self.complete(prompt, max_tokens=300)
        try:
            # Strip markdown code fences if present
            clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            return json.loads(clean)
        except json.JSONDecodeError:
            return {
                "risk_level": "medium",
                "risk_score": 50,
                "flags": ["parse_error"],
                "recommendation": "review",
                "reasoning": raw[:200],
            }

    def generate_restock_email(
        self, product_name: str, variant: str, current_qty: int, threshold: int
    ) -> str:
        prompt = f"""Write a concise internal inventory alert email body for the operations team.

Product: {product_name}
Variant: {variant}
Current stock: {current_qty} units
Alert threshold: {threshold} units

Keep it under 80 words. Include the key facts and a clear call-to-action to reorder."""
        return self.complete(prompt, max_tokens=200)

    def generate_review_response(
        self, product_name: str, rating: int, review_body: str
    ) -> str:
        sentiment = "positive" if rating >= 4 else ("neutral" if rating == 3 else "negative")
        prompt = f"""Write a professional, authentic store owner response to this {sentiment} product review.

Product: {product_name}
Rating: {rating}/5
Review: {review_body}

Guidelines:
- Thank the customer
- Address specific points they mentioned
- For negative reviews: acknowledge the issue and offer resolution
- Keep it under 80 words
- Don't be overly promotional"""
        return self.complete(prompt, max_tokens=200)

    def summarize_store_analytics(self, analytics: dict) -> str:
        prompt = f"""Analyze these Shopify store metrics and provide a concise executive summary with actionable insights.

Data:
{analytics}

Format:
1. Key highlights (2-3 bullet points)
2. Top concern
3. One specific recommended action

Keep it under 150 words."""
        return self.complete(prompt, max_tokens=400)


claude = ClaudeClient()
