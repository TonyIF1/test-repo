"""FastAPI webhook server — receives Shopify events and dispatches automations."""

import hashlib
import hmac
import base64
import logging

from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse

from .config import settings
from .automations import orders as order_automation
from .automations import products as product_automation
from .automations import customers as customer_automation
from .automations import inventory as inventory_automation

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Shopify × Claude Automation",
    description="Fully automated Shopify store management powered by Claude AI",
    version="1.0.0",
)

# ------------------------------------------------------------------
# Webhook signature verification
# ------------------------------------------------------------------

def _verify_shopify_hmac(body: bytes, hmac_header: str | None) -> None:
    if not hmac_header:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing HMAC header")
    digest = hmac.new(
        settings.shopify_webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).digest()
    computed = base64.b64encode(digest).decode()
    if not hmac.compare_digest(computed, hmac_header):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid HMAC signature")


# ------------------------------------------------------------------
# Webhook endpoints
# ------------------------------------------------------------------

@app.post("/webhooks/orders/create", tags=["Orders"])
async def webhook_order_created(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None),
):
    body = await request.body()
    _verify_shopify_hmac(body, x_shopify_hmac_sha256)
    payload = await request.json()
    result = await order_automation.handle_new_order(payload)
    return JSONResponse(content=result)


@app.post("/webhooks/orders/cancelled", tags=["Orders"])
async def webhook_order_cancelled(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None),
):
    body = await request.body()
    _verify_shopify_hmac(body, x_shopify_hmac_sha256)
    payload = await request.json()
    result = await order_automation.handle_order_cancelled(payload)
    return JSONResponse(content=result)


@app.post("/webhooks/fulfillments/create", tags=["Orders"])
async def webhook_fulfillment_created(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None),
):
    body = await request.body()
    _verify_shopify_hmac(body, x_shopify_hmac_sha256)
    payload = await request.json()
    result = await order_automation.handle_fulfillment_created(payload)
    return JSONResponse(content=result)


@app.post("/webhooks/products/create", tags=["Products"])
async def webhook_product_created(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None),
):
    body = await request.body()
    _verify_shopify_hmac(body, x_shopify_hmac_sha256)
    payload = await request.json()
    result = await product_automation.handle_product_created(payload)
    return JSONResponse(content=result)


@app.post("/webhooks/products/update", tags=["Products"])
async def webhook_product_updated(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None),
):
    body = await request.body()
    _verify_shopify_hmac(body, x_shopify_hmac_sha256)
    payload = await request.json()
    result = await product_automation.handle_product_updated(payload)
    return JSONResponse(content=result)


@app.post("/webhooks/customers/create", tags=["Customers"])
async def webhook_customer_created(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None),
):
    body = await request.body()
    _verify_shopify_hmac(body, x_shopify_hmac_sha256)
    payload = await request.json()
    result = await customer_automation.handle_customer_created(payload)
    return JSONResponse(content=result)


@app.post("/webhooks/inventory_levels/update", tags=["Inventory"])
async def webhook_inventory_updated(
    request: Request,
    x_shopify_hmac_sha256: str | None = Header(default=None),
):
    body = await request.body()
    _verify_shopify_hmac(body, x_shopify_hmac_sha256)
    payload = await request.json()
    result = await inventory_automation.handle_inventory_level_update(payload)
    return JSONResponse(content=result)


# ------------------------------------------------------------------
# On-demand action endpoints
# ------------------------------------------------------------------

@app.post("/actions/products/bulk-describe", tags=["Actions"])
async def action_bulk_describe(limit: int = 50):
    """Generate AI descriptions for all products missing one."""
    results = await product_automation.regenerate_descriptions_bulk(limit=limit)
    return {"processed": len(results), "results": results}


@app.post("/actions/support/draft", tags=["Actions"])
async def action_support_draft(order_id: int, customer_id: int, issue: str):
    """Generate a Claude-powered customer support email draft."""
    result = await customer_automation.draft_support_reply(order_id, customer_id, issue)
    return result


@app.post("/actions/customers/segment-vip", tags=["Actions"])
async def action_segment_vip(min_orders: int = 3, min_spend: float = 200.0):
    """Tag high-value customers as VIP."""
    result = await customer_automation.segment_customers_by_spend(min_orders, min_spend)
    return result


@app.get("/actions/inventory/low-stock", tags=["Actions"])
async def action_low_stock(threshold: int = 10):
    """Return all inventory items below the given threshold with AI restock alerts."""
    alerts = await inventory_automation.check_low_stock(threshold)
    return {"count": len(alerts), "alerts": alerts}


# ------------------------------------------------------------------
# Health check
# ------------------------------------------------------------------

@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "model": settings.claude_model}
