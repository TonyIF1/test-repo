# Shopify × Claude — Full Automation Integration

A production-ready Python service that connects your Shopify store to **Claude AI** for fully automated store management. It listens to Shopify webhooks and uses Claude to make intelligent decisions in real time.

---

## Features

| Area | Automation |
|------|-----------|
| **Orders** | AI fraud-risk scoring on every new order; automatic tagging + internal notes; fulfillment tracking |
| **Products** | Auto-generates SEO-optimized HTML descriptions for products with none; bulk backfill endpoint |
| **Customers** | Auto-tags new customers (marketing opt-in, VIP segmentation); Claude-drafted support email replies |
| **Inventory** | Low-stock detection with Claude-written restock alert messages |

---

## Architecture

```
Shopify Store
    │  webhooks (HMAC-verified)
    ▼
FastAPI Server  (main.py → shopify_claude/webhook_server.py)
    │
    ├── shopify_client.py   ← Shopify Admin REST API
    └── claude_client.py    ← Anthropic SDK (prompt caching enabled)
          │
          ├── automations/orders.py
          ├── automations/products.py
          ├── automations/customers.py
          └── automations/inventory.py
```

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in your Shopify and Anthropic credentials
```

### 3. Run the server

```bash
python main.py
# Server starts on http://0.0.0.0:8000
```

### 4. Expose to the internet (for Shopify webhooks)

Use [ngrok](https://ngrok.com) for local development:

```bash
ngrok http 8000
# Copy the https URL → use as your Shopify webhook base URL
```

### 5. Register Shopify webhooks

In **Shopify Admin → Settings → Notifications → Webhooks**, add:

| Topic | URL |
|-------|-----|
| `orders/create` | `https://your-domain/webhooks/orders/create` |
| `orders/cancelled` | `https://your-domain/webhooks/orders/cancelled` |
| `fulfillments/create` | `https://your-domain/webhooks/fulfillments/create` |
| `products/create` | `https://your-domain/webhooks/products/create` |
| `products/update` | `https://your-domain/webhooks/products/update` |
| `customers/create` | `https://your-domain/webhooks/customers/create` |
| `inventory_levels/update` | `https://your-domain/webhooks/inventory_levels/update` |

---

## On-Demand Actions

These REST endpoints can be triggered manually or by a scheduler (cron, Celery, etc.):

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/actions/products/bulk-describe?limit=50` | Generate descriptions for products missing one |
| `POST` | `/actions/support/draft?order_id=X&customer_id=Y&issue=...` | Draft a Claude support email |
| `POST` | `/actions/customers/segment-vip` | Tag VIP customers by spend |
| `GET`  | `/actions/inventory/low-stock?threshold=10` | List low-stock items with restock alerts |
| `GET`  | `/health` | Health check |

Interactive API docs: `http://localhost:8000/docs`

---

## Configuration Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SHOPIFY_STORE_DOMAIN` | ✅ | `mystore.myshopify.com` |
| `SHOPIFY_ACCESS_TOKEN` | ✅ | Admin API token |
| `SHOPIFY_WEBHOOK_SECRET` | ✅ | Webhook HMAC secret |
| `SHOPIFY_API_VERSION` | | Default: `2025-01` |
| `ANTHROPIC_API_KEY` | ✅ | Anthropic API key |
| `CLAUDE_MODEL` | | Default: `claude-sonnet-4-6` |
| `HOST` | | Default: `0.0.0.0` |
| `PORT` | | Default: `8000` |
| `LOG_LEVEL` | | Default: `info` |

---

## Security

- All incoming webhooks are verified with **HMAC-SHA256** against `SHOPIFY_WEBHOOK_SECRET`. Requests with invalid or missing signatures are rejected with `401 Unauthorized`.
- Never commit your `.env` file — it is in `.gitignore`.

---

## Extending

Add new automations by:
1. Creating a new module in `shopify_claude/automations/`
2. Importing and wiring it in `shopify_claude/webhook_server.py`
3. Registering the corresponding webhook topic in Shopify Admin
