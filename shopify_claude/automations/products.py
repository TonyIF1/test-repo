"""Product automation workflows powered by Claude."""

import logging

from ..claude_client import claude
from ..shopify_client import shopify

logger = logging.getLogger(__name__)


async def handle_product_created(payload: dict) -> dict:
    """
    Triggered on products/create webhook.
    - If the product has no description, auto-generates one with Claude
    - Stores a metafield indicating AI was used
    """
    product = payload.get("product", payload)
    product_id = product["id"]
    title = product.get("title", "")
    product_type = product.get("product_type", "Product")
    vendor = product.get("vendor", "")
    tags = [t.strip() for t in product.get("tags", "").split(",") if t.strip()]
    existing_body = (product.get("body_html") or "").strip()

    if not existing_body:
        logger.info("Generating description for new product: %s", title)
        description = claude.generate_product_description(
            product_name=title,
            product_type=product_type,
            vendor=vendor,
            tags=tags,
        )
        await shopify.update_product_description(product_id, description)
        await shopify.set_product_metafield(
            product_id,
            namespace="claude_ai",
            key="description_generated",
            value="true",
        )
        logger.info("Description generated for product %s", product_id)
        return {"product_id": product_id, "action": "description_generated"}

    logger.info("Product %s already has a description, skipping generation", product_id)
    return {"product_id": product_id, "action": "skipped"}


async def handle_product_updated(payload: dict) -> dict:
    """
    Triggered on products/update webhook.
    - Regenerates description when product type or vendor changes and description is empty
    """
    return await handle_product_created(payload)


async def regenerate_descriptions_bulk(limit: int = 50) -> list[dict]:
    """
    On-demand: iterate products with no description and fill them in with Claude.
    Returns a list of results per product.
    """
    products = await shopify.list_products(limit=limit)
    results = []
    for product in products:
        if not (product.get("body_html") or "").strip():
            result = await handle_product_created({"product": product})
            results.append(result)
    logger.info("Bulk description generation: %d products processed", len(results))
    return results
