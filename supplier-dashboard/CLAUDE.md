# KooKoo Supplier Portal — CLAUDE.md

## Project Overview
B2B Supplier Dashboard for KooKoo & Co SRL (kookoo.ro). Allows product suppliers (distributors) to monitor real-time performance of their products sold through KooKoo's online store.

## Tech Stack
- **Frontend**: Next.js 14 (App Router, TypeScript, Tailwind CSS)
- **Backend/API**: n8n (kookooandco.app.n8n.cloud) as middleware
- **Data Source**: Odoo 16 ERP via n8n Universal Proxy
- **Auth**: JWT stored in httpOnly cookie (signed with `jose`)
- **Data Fetching**: TanStack Query (React Query)
- **Charts**: Recharts
- **Deployment**: Vercel (frontend) + existing n8n instance

## Architecture
```
Browser → Next.js (Vercel) → n8n Webhooks → Odoo 16 ERP
```

Every n8n workflow extracts `partner_id` from the `X-Partner-Id` header (set by Next.js after JWT validation). **The frontend NEVER sends partner_id — it is always server-side derived.**

## Security Rules
1. JWT stored in httpOnly cookie (never localStorage)
2. middleware.ts validates JWT on ALL `/dashboard/*` routes
3. All n8n webhooks require `X-Webhook-Secret` header
4. Passwords stored as bcrypt hashes in n8n env vars
5. Rate limiting on login: 5 attempts / 15 min per IP
6. No monetary values displayed anywhere
7. Customer info: company name ONLY (no contacts)

## Key Files
- `middleware.ts` — JWT validation + rate limiting
- `lib/auth.ts` — JWT sign/verify with `jose`
- `lib/api.ts` — Fetch wrappers (client-side)
- `lib/types.ts` — TypeScript interfaces
- `lib/constants.ts` — n8n URLs, config
- `app/api/auth/login/route.ts` — Calls n8n auth webhook, sets httpOnly cookie
- `app/dashboard/` — Protected dashboard pages
- `n8n-workflows/` — Importable n8n workflow JSONs

## Environment Variables
See `.env.example` for all required variables. Key ones:
- `JWT_SECRET` — Min 32 chars, used to sign/verify JWTs
- `N8N_WEBHOOK_SECRET` — Shared secret between Next.js and n8n
- `N8N_BASE_URL` — n8n instance URL

## n8n Setup
1. In n8n, set env var `SUPPLIER_USERS` as JSON array:
```json
[
  {
    "username": "supplier_name",
    "password_hash": "$2b$10$...",
    "partner_id": 42,
    "display_name": "Supplier Display Name"
  }
]
```
2. Replace `your_db` in workflow params with actual Odoo database name
3. Replace `admin_password` with Odoo API password
4. Import all JSON files from `n8n-workflows/` directory

## Data Model (Odoo)
- `product.supplierinfo` — maps suppliers to products
- `stock.quant` — stock quantities (internal locations only)
- `sale.order` + `sale.order.line` — orders filtered to `['sale', 'done']`
- Query chain: supplierinfo → product.product → sale.order.line → sale.order

## Adding a New Supplier
1. Generate bcrypt hash: `node -e "const b=require('bcryptjs');b.hash('password',10).then(console.log)"`
2. Add entry to `SUPPLIER_USERS` n8n env var
3. Find `partner_id` in Odoo: Contacts → search supplier → copy ID from URL
4. Redeploy/restart n8n (env var changes require restart)

## Romanian UI Notes
- Dates: DD.MM.YYYY format
- Numbers: 1.234,56 (dot=thousands, comma=decimal)
- All labels in Romanian
- Error messages in Romanian

## Data Refresh Intervals
- KPIs: every 10 minutes
- Orders: every 5 minutes
- Stock: every 5 minutes
