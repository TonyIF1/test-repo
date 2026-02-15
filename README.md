# AI Accounting Platform - Romanian Specialist

A full-stack AI-powered accounting platform specialized in **Romanian accounting** (contabilitate romaneasca), with built-in expertise from **Odoo** and **Saga C** — the two most widely used accounting systems in Romania.

## What This Platform Does

This platform combines modern AI capabilities with deep Romanian accounting knowledge:

- **Romanian Chart of Accounts** (Planul de Conturi conform OMFP 1802/2014)
- **TVA (VAT) calculations** at all Romanian rates (19%, 9%, 5%)
- **Salary calculations** with CAS, CASS, CAM, and income tax
- **e-Factura** (ANAF electronic invoicing) - UBL 2.1 XML generation
- **Declaratia 394** - TVA summary declaration generation
- **Impozit pe profit** (16%) and **impozit micro** (1%/3%) calculations
- **Odoo ERP sync** - Import/export accounts, invoices, journal entries
- **Saga C integration** - CSV import/export in Saga's native format
- **AI-powered OCR** for Romanian receipts (bonuri fiscale, facturi)
- **AI transaction categorization** mapped to Romanian account codes
- **Cash flow forecasting** with confidence intervals

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Frontend                          │
│          React + TypeScript + Tailwind CSS           │
│  ┌──────────┬──────────┬──────────┬──────────────┐  │
│  │Dashboard │Transac-  │Facturi   │Rapoarte &    │  │
│  │& Stats   │tii       │(AR/AP)   │Previziuni    │  │
│  └──────────┴──────────┴──────────┴──────────────┘  │
└────────────────────────┬────────────────────────────┘
                         │ REST API
┌────────────────────────┴────────────────────────────┐
│                    Backend                           │
│               FastAPI + SQLAlchemy                   │
│  ┌──────────┬──────────┬──────────┬──────────────┐  │
│  │Auth &    │Double-   │Facturi & │Rapoarte      │  │
│  │Users     │Entry     │e-Factura │Financiare    │  │
│  │          │Ledger    │          │              │  │
│  └──────────┴──────────┴──────────┴──────────────┘  │
│  ┌──────────── Romanian Accounting ──────────────┐  │
│  │ Planul de  │ TVA/CAS/ │ e-Factura │ D394      │  │
│  │ Conturi    │ CASS Calc│ ANAF XML  │ Generator │  │
│  └────────────┴──────────┴───────────┴───────────┘  │
│  ┌─────────────── AI Layer ──────────────────────┐  │
│  │ Transaction   │ Receipt OCR  │ Cash Flow      │  │
│  │ Categorizer   │ (Vision AI)  │ Forecaster     │  │
│  └───────────────┴──────────────┴────────────────┘  │
│  ┌─────────── Integrations ──────────────────────┐  │
│  │ Odoo ERP (XML-RPC)  │  Saga C (CSV/DBF)      │  │
│  └──────────────────────┴────────────────────────┘  │
└────────────────────────┬────────────────────────────┘
                         │
           ┌─────────────┴─────────────┐
           │  PostgreSQL  │   Redis    │
           │  (Data)      │  (Cache)   │
           └───────────────────────────┘
```

## Tech Stack

| Layer        | Technology                                               |
|--------------|----------------------------------------------------------|
| Frontend     | React 18, TypeScript, Tailwind CSS, Vite                 |
| State        | Zustand (auth), TanStack Query (server state)            |
| Charts       | Recharts                                                 |
| Backend      | Python 3.11+, FastAPI, Pydantic v2                       |
| ORM          | SQLAlchemy 2.0 (async), Alembic migrations               |
| Database     | PostgreSQL 16                                            |
| Cache        | Redis 7                                                  |
| AI/ML        | OpenAI GPT-4o (categorization, OCR), scikit-learn        |
| Auth         | JWT (python-jose), bcrypt                                |
| Integrations | Odoo XML-RPC, Saga C CSV                                 |
| Deploy       | Docker Compose                                           |

## Romanian Accounting Features

### Planul de Conturi (Chart of Accounts)
Full Romanian chart of accounts per OMFP 1802/2014:
- Clasa 1: Capitaluri (Equity)
- Clasa 2: Imobilizari (Fixed Assets)
- Clasa 3: Stocuri (Inventory)
- Clasa 4: Terti - Clienti, Furnizori, TVA (Receivables/Payables/VAT)
- Clasa 5: Trezorerie (Cash & Bank)
- Clasa 6: Cheltuieli (Expenses)
- Clasa 7: Venituri (Revenue)

### Tax Calculations
- **TVA** at 19% (standard), 9% (reduced), 5% (super-reduced)
- **Impozit pe profit**: 16% corporate tax
- **Impozit micro**: 1% (with employees) / 3% (without)
- **Salary**: CAS 25%, CASS 10%, impozit salarii 10%, CAM 2.25%

### e-Factura (ANAF)
- UBL 2.1 XML generation compliant with CIUS-RO
- Ready for ANAF SPV submission
- Supports both B2B and B2G invoicing

### Declaratia 394
- Automated D394 VAT summary declaration
- Cross-references sales and purchase invoices
- XML generation for ANAF submission

## Odoo Integration

Sync bidirectionally with Odoo ERP (v16/17, Romanian localization):

```
POST /api/v1/integrations/odoo/test-connection    # Test Odoo connection
POST /api/v1/integrations/odoo/sync-accounts      # Import chart of accounts
POST /api/v1/integrations/odoo/sync-invoices       # Import invoices
```

Supports: Chart of accounts, partners, invoices, journal entries, TVA reports.

## Saga C Integration

Import/export data in Saga C's native format:

```
GET  /api/v1/integrations/saga/template    # Download import template
POST /api/v1/integrations/saga/import      # Import from Saga CSV
POST /api/v1/integrations/saga/export      # Export to Saga CSV
```

Supports: All Saga document types (FE, FP, NC, CH, EB, BC, NR, DP, SS).

## Quick Start

### Using Docker (recommended)

```bash
cd docker
docker compose up -d
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/api/docs

### Manual Setup

#### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env
# Edit .env with your settings

alembic upgrade head
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Initial Setup

After starting the platform, seed the Romanian chart of accounts:
```bash
# Register, then call:
POST /api/v1/ro/accounts/seed-romanian
```

## API Endpoints

### Core Accounting
| Method | Endpoint                              | Description                      |
|--------|---------------------------------------|----------------------------------|
| POST   | `/api/v1/auth/register`               | Register new user                |
| POST   | `/api/v1/auth/login`                  | Login                            |
| GET    | `/api/v1/accounts`                    | List chart of accounts           |
| POST   | `/api/v1/accounts`                    | Create account                   |
| GET    | `/api/v1/transactions`                | List transactions                |
| POST   | `/api/v1/transactions`                | Create transaction               |
| POST   | `/api/v1/transactions/{id}/categorize`| AI categorize transaction        |
| GET    | `/api/v1/invoices`                    | List invoices                    |
| POST   | `/api/v1/invoices`                    | Create invoice                   |
| POST   | `/api/v1/receipts`                    | Upload receipt for OCR           |

### Romanian Specific
| Method | Endpoint                              | Description                      |
|--------|---------------------------------------|----------------------------------|
| POST   | `/api/v1/ro/tva/calculate`            | Calculate TVA (VAT)              |
| POST   | `/api/v1/ro/salary/calculate`         | Calculate net salary             |
| POST   | `/api/v1/ro/tax/profit`               | Calculate corporate tax          |
| POST   | `/api/v1/ro/tax/micro`                | Calculate micro-enterprise tax   |
| POST   | `/api/v1/ro/accounts/seed-romanian`   | Seed Romanian chart of accounts  |

### Reports
| Method | Endpoint                              | Description                      |
|--------|---------------------------------------|----------------------------------|
| GET    | `/api/v1/reports/balance-sheet`       | Bilant (Balance sheet)           |
| GET    | `/api/v1/reports/income-statement`    | Cont de profit si pierdere       |
| GET    | `/api/v1/reports/cash-flow-forecast`  | AI cash flow forecast            |

### Integrations
| Method | Endpoint                                   | Description                 |
|--------|--------------------------------------------|-----------------------------|
| POST   | `/api/v1/integrations/odoo/test-connection`| Test Odoo connection        |
| POST   | `/api/v1/integrations/odoo/sync-accounts`  | Sync accounts from Odoo     |
| POST   | `/api/v1/integrations/odoo/sync-invoices`  | Sync invoices from Odoo     |
| GET    | `/api/v1/integrations/saga/template`       | Get Saga import template    |
| POST   | `/api/v1/integrations/saga/import`         | Import from Saga C          |
| POST   | `/api/v1/integrations/saga/export`         | Export to Saga C            |

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes/              # FastAPI route handlers
│   │   │   ├── auth.py              # Authentication
│   │   │   ├── accounts.py          # Chart of accounts CRUD
│   │   │   ├── transactions.py      # Transactions & journal entries
│   │   │   ├── invoices.py          # Invoice management
│   │   │   ├── receipts.py          # Receipt upload & OCR
│   │   │   ├── reports.py           # Financial reports
│   │   │   ├── romanian.py          # Romanian tax/TVA endpoints
│   │   │   └── integrations.py      # Odoo & Saga sync
│   │   ├── core/                    # Config, security, dependencies
│   │   ├── db/                      # Database engine & session
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   ├── schemas/                 # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── ai/                  # AI: categorizer, OCR, forecaster
│   │   │   ├── romanian/            # RO: chart of accounts, tax, e-Factura, D394
│   │   │   └── integrations/        # Odoo XML-RPC, Saga C CSV
│   │   └── main.py                  # FastAPI app entry point
│   ├── alembic/                     # Database migrations
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/              # React components by feature
│   │   ├── hooks/                   # Data fetching hooks
│   │   ├── services/                # API client
│   │   ├── store/                   # State management
│   │   ├── types/                   # TypeScript types
│   │   └── utils/                   # Formatting helpers
│   ├── package.json
│   └── vite.config.ts
└── docker/
    ├── docker-compose.yml
    ├── Dockerfile.backend
    └── Dockerfile.frontend
```

## Configuration

| Variable           | Description                        | Default        |
|--------------------|------------------------------------|----------------|
| `DATABASE_URL`     | PostgreSQL connection string       | localhost:5432  |
| `SECRET_KEY`       | JWT signing key                    | (change)       |
| `OPENAI_API_KEY`   | OpenAI key for AI features         | (optional)     |
| `ODOO_URL`         | Odoo instance URL                  | (optional)     |
| `ODOO_DB`          | Odoo database name                 | (optional)     |
| `ODOO_USERNAME`    | Odoo username                      | (optional)     |
| `ODOO_PASSWORD`    | Odoo password/API key              | (optional)     |
| `DEFAULT_CURRENCY` | Default currency                   | RON            |
| `DEFAULT_TVA_RATE` | Default TVA rate                   | 0.19           |

AI features work without an OpenAI key using rule-based fallbacks. Odoo and Saga integrations are optional.
