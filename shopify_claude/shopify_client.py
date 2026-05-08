import hashlib
import hmac
import base64
from typing import Any

import httpx

from .config import settings


class ShopifyClient:
    """Async Shopify Admin REST API client."""

    def __init__(self) -> None:
        self._base = (
            f"https://{settings.shopify_store_domain}/admin/api"
            f"/{settings.shopify_api_version}"
        )
        self._headers = {
            "X-Shopify-Access-Token": settings.shopify_access_token,
            "Content-Type": "application/json",
        }

    # ------------------------------------------------------------------
    # Webhook verification
    # ------------------------------------------------------------------

    @staticmethod
    def verify_webhook(body: bytes, hmac_header: str) -> bool:
        digest = hmac.new(
            settings.shopify_webhook_secret.encode(),
            body,
            hashlib.sha256,
        ).digest()
        computed = base64.b64encode(digest).decode()
        return hmac.compare_digest(computed, hmac_header)

    # ------------------------------------------------------------------
    # Orders
    # ------------------------------------------------------------------

    async def get_order(self, order_id: int) -> dict:
        return await self._get(f"/orders/{order_id}.json")

    async def list_orders(self, **params) -> list[dict]:
        data = await self._get("/orders.json", params=params)
        return data.get("orders", [])

    async def cancel_order(self, order_id: int, reason: str = "other") -> dict:
        return await self._post(
            f"/orders/{order_id}/cancel.json", json={"reason": reason}
        )

    async def create_order_note(self, order_id: int, note: str) -> dict:
        return await self._put(
            f"/orders/{order_id}.json", json={"order": {"note": note}}
        )

    async def add_order_tag(self, order_id: int, tag: str) -> dict:
        order = await self.get_order(order_id)
        existing = order.get("order", {}).get("tags", "")
        tags = f"{existing}, {tag}".strip(", ") if existing else tag
        return await self._put(
            f"/orders/{order_id}.json", json={"order": {"tags": tags}}
        )

    # ------------------------------------------------------------------
    # Products
    # ------------------------------------------------------------------

    async def get_product(self, product_id: int) -> dict:
        return await self._get(f"/products/{product_id}.json")

    async def list_products(self, **params) -> list[dict]:
        data = await self._get("/products.json", params=params)
        return data.get("products", [])

    async def update_product(self, product_id: int, payload: dict) -> dict:
        return await self._put(
            f"/products/{product_id}.json", json={"product": payload}
        )

    async def update_product_description(
        self, product_id: int, body_html: str
    ) -> dict:
        return await self.update_product(product_id, {"body_html": body_html})

    # ------------------------------------------------------------------
    # Customers
    # ------------------------------------------------------------------

    async def get_customer(self, customer_id: int) -> dict:
        return await self._get(f"/customers/{customer_id}.json")

    async def search_customers(self, query: str) -> list[dict]:
        data = await self._get("/customers/search.json", params={"query": query})
        return data.get("customers", [])

    async def add_customer_note(self, customer_id: int, note: str) -> dict:
        return await self._put(
            f"/customers/{customer_id}.json",
            json={"customer": {"note": note}},
        )

    async def add_customer_tag(self, customer_id: int, tag: str) -> dict:
        customer = await self.get_customer(customer_id)
        existing = customer.get("customer", {}).get("tags", "")
        tags = f"{existing}, {tag}".strip(", ") if existing else tag
        return await self._put(
            f"/customers/{customer_id}.json",
            json={"customer": {"tags": tags}},
        )

    # ------------------------------------------------------------------
    # Draft orders (for customer communication)
    # ------------------------------------------------------------------

    async def send_customer_email(
        self, order_id: int, subject: str, body: str
    ) -> dict:
        return await self._post(
            f"/orders/{order_id}/send_fulfillment_receipt.json",
            json={"fulfillment_receipt": {"from": subject, "message": body}},
        )

    # ------------------------------------------------------------------
    # Inventory
    # ------------------------------------------------------------------

    async def list_inventory_levels(self, location_id: int) -> list[dict]:
        data = await self._get(
            "/inventory_levels.json", params={"location_ids": location_id}
        )
        return data.get("inventory_levels", [])

    async def get_locations(self) -> list[dict]:
        data = await self._get("/locations.json")
        return data.get("locations", [])

    # ------------------------------------------------------------------
    # Metafields (store AI-generated metadata)
    # ------------------------------------------------------------------

    async def set_product_metafield(
        self,
        product_id: int,
        namespace: str,
        key: str,
        value: str,
        value_type: str = "string",
    ) -> dict:
        return await self._post(
            f"/products/{product_id}/metafields.json",
            json={
                "metafield": {
                    "namespace": namespace,
                    "key": key,
                    "value": value,
                    "type": value_type,
                }
            },
        )

    # ------------------------------------------------------------------
    # HTTP helpers
    # ------------------------------------------------------------------

    async def _get(self, path: str, params: dict | None = None) -> Any:
        async with httpx.AsyncClient(headers=self._headers, timeout=30) as client:
            r = await client.get(self._base + path, params=params)
            r.raise_for_status()
            return r.json()

    async def _post(self, path: str, json: dict) -> Any:
        async with httpx.AsyncClient(headers=self._headers, timeout=30) as client:
            r = await client.post(self._base + path, json=json)
            r.raise_for_status()
            return r.json()

    async def _put(self, path: str, json: dict) -> Any:
        async with httpx.AsyncClient(headers=self._headers, timeout=30) as client:
            r = await client.put(self._base + path, json=json)
            r.raise_for_status()
            return r.json()


shopify = ShopifyClient()
