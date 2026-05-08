"""Customer automation workflows powered by Claude."""

import logging

from ..claude_client import claude
from ..shopify_client import shopify

logger = logging.getLogger(__name__)


async def handle_customer_created(payload: dict) -> dict:
    """
    Triggered on customers/create webhook.
    - Tags new customers for segmentation
    """
    customer = payload.get("customer", payload)
    customer_id = customer["id"]
    email = customer.get("email", "")
    accepts_marketing = customer.get("accepts_marketing", False)

    tag = "marketing-opted-in" if accepts_marketing else "marketing-opted-out"
    await shopify.add_customer_tag(customer_id, tag)
    await shopify.add_customer_tag(customer_id, "ai-onboarded")

    logger.info("Customer %s onboarded, tagged: %s", email, tag)
    return {"customer_id": customer_id, "email": email, "tag": tag}


async def draft_support_reply(
    order_id: int,
    customer_id: int,
    issue_description: str,
) -> dict:
    """
    On-demand: generate a Claude-powered customer support email draft.
    Returns the draft for human review before sending.
    """
    customer_data = await shopify.get_customer(customer_id)
    customer = customer_data.get("customer", {})
    customer_name = customer.get("first_name", "Customer")

    order_data = await shopify.get_order(order_id)
    order = order_data.get("order", {})
    order_details = {
        "order_number": order.get("order_number"),
        "financial_status": order.get("financial_status"),
        "fulfillment_status": order.get("fulfillment_status"),
        "total_price": order.get("total_price"),
        "created_at": order.get("created_at"),
        "line_items": [
            {"title": li.get("title"), "quantity": li.get("quantity")}
            for li in order.get("line_items", [])[:5]
        ],
    }

    draft = claude.draft_customer_support_reply(
        customer_name=customer_name,
        order_id=str(order_id),
        issue=issue_description,
        order_details=order_details,
    )

    # Tag customer so team knows a draft is ready
    await shopify.add_customer_tag(customer_id, "support-draft-ready")
    note = f"[AI Support Draft]\nIssue: {issue_description}\n\nDraft reply:\n{draft}"
    await shopify.add_customer_note(customer_id, note)

    logger.info("Support draft generated for customer %s, order %s", customer_id, order_id)
    return {
        "customer_id": customer_id,
        "order_id": order_id,
        "draft": draft,
    }


async def segment_customers_by_spend(min_orders: int = 3, min_spend: float = 200.0) -> dict:
    """
    On-demand: find high-value customers and tag them for VIP segmentation.
    Returns counts of tagged customers.
    """
    customers = await shopify.search_customers(f"orders_count:>={min_orders}")
    tagged = 0
    for customer in customers:
        total = float(customer.get("total_spent", 0))
        if total >= min_spend:
            await shopify.add_customer_tag(customer["id"], "ai-vip")
            tagged += 1

    logger.info("VIP segmentation: %d customers tagged", tagged)
    return {"total_checked": len(customers), "vip_tagged": tagged}
