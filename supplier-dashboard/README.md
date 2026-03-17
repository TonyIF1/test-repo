# KooKoo Supplier Portal

A secure B2B dashboard for KooKoo & Co SRL product suppliers to monitor real-time performance of their products on kookoo.ro.

## Features

- **Secure multi-tenant auth** — JWT in httpOnly cookie, each supplier sees only their data
- **KPI Dashboard** — Units sold, order count, SKUs in stock, top product (with month-over-month delta)
- **Sales Chart** — Line chart of daily quantities sold over the last 30 days
- **Orders Table** — Paginated orders with date filters and CSV export
- **Stock Table** — All SKUs with status badges (În stoc / Stoc redus / Epuizat), sorted low-stock first
- **Auto-refresh** — Data refreshes every 5 minutes without page reload
- **Romanian UI** — All labels, messages, and date/number formats in Romanian
- **Mobile-first** — Responsive layout, works on 375px+ viewports

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS |
| Data fetching | TanStack Query (React Query) |
| Charts | Recharts |
| Auth | JWT (`jose`), httpOnly cookies |
| Backend/API | n8n webhooks |
| Data source | Odoo 16 ERP (via n8n Universal Proxy) |
| Deployment | Vercel |

## Setup Instructions

### 1. Clone and install dependencies

```bash
cd supplier-dashboard
npm install
```

### 2. Configure environment variables

```bash
cp .env.example .env.local
```

Edit `.env.local`:

```bash
N8N_BASE_URL=https://kookooandco.app.n8n.cloud
N8N_WEBHOOK_PATH_AUTH=/webhook/supplier-auth
N8N_WEBHOOK_PATH_KPIS=/webhook/supplier-kpis
N8N_WEBHOOK_PATH_ORDERS=/webhook/supplier-orders
N8N_WEBHOOK_PATH_STOCK=/webhook/supplier-stock
N8N_WEBHOOK_PATH_REFRESH=/webhook/supplier-refresh
N8N_WEBHOOK_SECRET=generate-a-random-32-char-secret-here
JWT_SECRET=another-random-32-char-secret-here
NEXT_PUBLIC_APP_NAME=KooKoo Supplier Portal
```

Generate secrets:
```bash
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
```

### 3. Import n8n workflows

1. Open your n8n instance at `kookooandco.app.n8n.cloud`
2. Go to **Workflows** → **Import from file**
3. Import each file from `n8n-workflows/`:
   - `auth-login.json`
   - `auth-refresh.json`
   - `dashboard-kpis.json`
   - `dashboard-orders.json`
   - `dashboard-stock.json`
4. Activate all workflows

### 4. Configure n8n environment variables

In n8n, go to **Settings** → **Environment Variables** and add:

```
N8N_WEBHOOK_SECRET=<same value as in .env.local>
SUPPLIER_USERS=[{"username":"user1","password_hash":"$2b$10$...","partner_id":42,"display_name":"Supplier Name"}]
```

### 5. Update Odoo connection in n8n workflows

In each workflow, update the Odoo JSON-RPC calls:
- Replace `your_db` with your actual Odoo database name
- Replace `admin_password` with your Odoo admin/API password
- The Odoo proxy URL and API key are pre-configured

### 6. Run the development server

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

## Adding a New Supplier (5-minute guide)

1. **Find the supplier's partner_id in Odoo:**
   - Go to Contacts in Odoo
   - Search for the supplier company
   - The ID is visible in the URL: `/web#id=42&model=res.partner`

2. **Generate a bcrypt password hash:**
   ```bash
   node -e "const b=require('bcryptjs');b.hash('their_password',10).then(h=>console.log(h))"
   ```

3. **Add the supplier to n8n env var `SUPPLIER_USERS`:**
   ```json
   [
     {
       "username": "fritz_kola",
       "password_hash": "$2b$10$generated_hash_here",
       "partner_id": 42,
       "display_name": "Fritz-Kola România"
     }
   ]
   ```

4. **Restart n8n** (environment variable changes require a restart)

5. **Test login** at `/login` with the new credentials

## n8n Workflow Reference

| Workflow | Webhook Path | Method | Description |
|----------|-------------|--------|-------------|
| `auth-login.json` | `/webhook/supplier-auth` | POST | Validates credentials, returns partner_id |
| `auth-refresh.json` | `/webhook/supplier-refresh` | POST | Acknowledges token refresh |
| `dashboard-kpis.json` | `/webhook/supplier-kpis` | GET | KPIs + daily sales for chart |
| `dashboard-orders.json` | `/webhook/supplier-orders` | GET | Paginated orders with filters |
| `dashboard-stock.json` | `/webhook/supplier-stock` | GET | Current stock per SKU |

### Security: All workflows validate:
- `X-Webhook-Secret` header matches `N8N_WEBHOOK_SECRET` env var
- `X-Partner-Id` header (set by Next.js after JWT validation)
- **The frontend never sends partner_id — always server-side derived**

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `N8N_BASE_URL` | Yes | n8n instance base URL |
| `N8N_WEBHOOK_PATH_AUTH` | Yes | Auth webhook path |
| `N8N_WEBHOOK_PATH_KPIS` | Yes | KPIs webhook path |
| `N8N_WEBHOOK_PATH_ORDERS` | Yes | Orders webhook path |
| `N8N_WEBHOOK_PATH_STOCK` | Yes | Stock webhook path |
| `N8N_WEBHOOK_PATH_REFRESH` | Yes | Token refresh webhook path |
| `N8N_WEBHOOK_SECRET` | Yes | Shared secret (min 32 chars) |
| `JWT_SECRET` | Yes | JWT signing secret (min 32 chars) |
| `NEXT_PUBLIC_APP_NAME` | No | App name shown in UI |

## Deployment on Vercel

1. Push the `supplier-dashboard` directory to GitHub
2. Import the project in Vercel
3. Add all environment variables from `.env.example` in Vercel project settings
4. Deploy

**Important:** After deploying, update n8n CORS settings to allow requests only from your Vercel domain.

## Odoo Data Mapping

```
product.supplierinfo.partner_id = supplier_partner_id
  → product.supplierinfo.product_tmpl_id
  → product.product (variants)
  → sale.order.line WHERE product_id IN (variants)
  → sale.order WHERE state IN ['sale', 'done']

stock.quant WHERE product_id IN (variants) AND location_id.usage = 'internal'
```

## Project Structure

```
supplier-dashboard/
├── app/
│   ├── api/auth/          # Login, logout, refresh endpoints
│   ├── api/kpis/          # KPIs proxy endpoint
│   ├── api/orders/        # Orders proxy endpoint
│   ├── api/stock/         # Stock proxy endpoint
│   ├── dashboard/         # Protected dashboard pages
│   └── login/             # Login page
├── components/            # React components
├── lib/                   # Types, utils, API client
├── middleware.ts           # JWT validation + rate limiting
└── n8n-workflows/         # Importable n8n workflow JSONs
```

## Security Notes

- Passwords are **never** stored in plaintext — bcrypt hashes only
- JWTs are stored in **httpOnly cookies** (not accessible via JavaScript)
- Rate limiting: 5 login attempts per IP per 15 minutes
- All data isolation enforced server-side via `partner_id` from JWT
- No monetary values or customer contact details exposed
