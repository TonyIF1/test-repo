"""Order automation workflows powered by Claude."""

import logging

from ..claude_client import claude
from ..shopify_client import shopify

logger = logging.getLogger(__name__)


async def handle_new_order(payload: dict) -> dict:
    """
    Triggered on orders/create webhook.
    - Runs AI fraud-risk classification
    - Tags order with risk level
    - Adds internal note with Claude's reasoning
    """
    order = payload.get("order", payload)
    order_id = order["id"]
    order_number = order.get("order_number", order_id)

    logger.info("Analyzing order #%s for fraud risk", order_number)

    risk = claude.classify_order_risk(order)
    risk_level = risk.get("risk_level", "medium")
    recommendation = risk.get("recommendation", "review")
    reasoning = risk.get("reasoning", "")
    flags = risk.get("flags", [])

    # Tag the order with AI risk assessment
    await shopify.add_order_tag(order_id, f"ai-risk:{risk_level}")
    if recommendation == "review":
        await shopify.add_order_tag(order_id, "ai-review-required")

    # Write internal note
    note = (
        f"[AI Risk Analysis] Level: {risk_level.upper()} | "
        f"Score: {risk.get('risk_score', '?')}/100 | "
        f"Action: {recommendation.upper()}\n"
        f"Flags: {', '.join(flags) if flags else 'none'}\n"
        f"Reasoning: {reasoning}"
    )
    await shopify.create_order_note(order_id, note)

    logger.info(
        "Order #%s → risk=%s, recommendation=%s", order_number, risk_level, recommendation
    )
    return {"order_id": order_id, "risk": risk}


async def handle_order_cancelled(payload: dict) -> dict:
    """
    Triggered on orders/cancelled webhook.
    - Logs cancellation with AI-generated summary note
    """
    order = payload.get("order", payload)
    order_id = order["id"]
    cancel_reason = order.get("cancel_reason", "unknown")
    financial_status = order.get("financial_status", "unknown")

    note = (
        f"[AI Log] Order cancelled automatically. "
        f"Reason: {cancel_reason} | Financial status: {financial_status}"
    )
    await shopify.create_order_note(order_id, note)
    logger.info("Order #%s cancellation logged", order_id)
    return {"order_id": order_id, "cancel_reason": cancel_reason}


async def handle_fulfillment_created(payload: dict) -> dict:
    """
    Triggered on fulfillments/create webhook.
    - Tags order as ai-fulfilled for tracking
    """
    fulfillment = payload.get("fulfillment", payload)
    order_id = fulfillment.get("order_id")
    tracking_number = fulfillment.get("tracking_number", "N/A")

    if order_id:
        await shopify.add_order_tag(order_id, "ai-fulfillment-tracked")
        note = f"[AI Log] Fulfillment created. Tracking: {tracking_number}"
        await shopify.create_order_note(order_id, note)
        logger.info("Fulfillment tracked for order %s", order_id)

    return {"order_id": order_id, "tracking_number": tracking_number}
