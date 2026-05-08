"""Inventory monitoring and alert automation powered by Claude."""

import logging

from ..claude_client import claude
from ..shopify_client import shopify

logger = logging.getLogger(__name__)

DEFAULT_LOW_STOCK_THRESHOLD = 10


async def check_low_stock(threshold: int = DEFAULT_LOW_STOCK_THRESHOLD) -> list[dict]:
    """
    On-demand or scheduled: scan inventory levels and return items below threshold.
    For each low-stock item, generates a Claude-powered restock alert message.
    """
    locations = await shopify.get_locations()
    if not locations:
        logger.warning("No locations found in Shopify account")
        return []

    alerts = []
    for location in locations:
        levels = await shopify.list_inventory_levels(location["id"])
        for level in levels:
            qty = level.get("available", 0) or 0
            if qty <= threshold:
                inventory_item_id = level.get("inventory_item_id")
                alert_body = claude.generate_restock_email(
                    product_name=f"Inventory Item #{inventory_item_id}",
                    variant=f"Location: {location.get('name', 'unknown')}",
                    current_qty=qty,
                    threshold=threshold,
                )
                alerts.append(
                    {
                        "inventory_item_id": inventory_item_id,
                        "location": location.get("name"),
                        "available": qty,
                        "threshold": threshold,
                        "alert_message": alert_body,
                    }
                )
                logger.warning(
                    "Low stock: item %s at %s has %d units",
                    inventory_item_id,
                    location.get("name"),
                    qty,
                )

    return alerts


async def handle_inventory_level_update(payload: dict) -> dict:
    """
    Triggered on inventory_levels/update webhook.
    Flags items that just dropped below threshold.
    """
    level = payload.get("inventory_level", payload)
    qty = level.get("available", 0) or 0
    inventory_item_id = level.get("inventory_item_id")
    location_id = level.get("location_id")

    result = {"inventory_item_id": inventory_item_id, "available": qty, "alerted": False}

    if qty <= DEFAULT_LOW_STOCK_THRESHOLD:
        alert = claude.generate_restock_email(
            product_name=f"Item #{inventory_item_id}",
            variant=f"Location #{location_id}",
            current_qty=qty,
            threshold=DEFAULT_LOW_STOCK_THRESHOLD,
        )
        logger.warning("LOW STOCK ALERT — Item %s: %d units\n%s", inventory_item_id, qty, alert)
        result["alerted"] = True
        result["alert_message"] = alert

    return result
