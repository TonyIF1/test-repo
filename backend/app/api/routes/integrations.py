"""Integration API routes for Odoo and Saga C sync."""

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel

from app.core.deps import CurrentUser, DbSession
from app.services.integrations.saga import (
    export_transactions_to_saga_csv,
    generate_saga_import_template,
    import_saga_csv_transactions,
)

router = APIRouter(prefix="/integrations", tags=["integrations"])


# ── Odoo ──


class OdooConnectRequest(BaseModel):
    url: str
    db: str
    username: str
    password: str


@router.post("/odoo/test-connection")
async def test_odoo_connection(body: OdooConnectRequest) -> dict:
    """Test connection to an Odoo instance."""
    from app.services.integrations.odoo import OdooClient, OdooConfig

    config = OdooConfig(url=body.url, db=body.db, username=body.username, password=body.password)
    client = OdooClient(config)
    try:
        uid = client.authenticate()
        return {"status": "connected", "user_id": uid}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Connection failed: {e}")


@router.post("/odoo/sync-accounts")
async def sync_odoo_accounts(body: OdooConnectRequest, db: DbSession, user: CurrentUser) -> dict:
    """Sync chart of accounts from Odoo."""
    from app.services.integrations.odoo import OdooClient, OdooConfig, sync_accounts_from_odoo
    from app.models.account import Account

    if not user.organization_id:
        raise HTTPException(status_code=400, detail="User must belong to an organization")

    config = OdooConfig(url=body.url, db=body.db, username=body.username, password=body.password)
    client = OdooClient(config)
    client.authenticate()

    accounts = sync_accounts_from_odoo(client)
    created = 0
    for acc in accounts:
        db.add(Account(
            organization_id=user.organization_id,
            code=acc["code"],
            name=acc["name"],
            account_type=acc["account_type"],
            is_active=acc["is_active"],
        ))
        created += 1

    await db.commit()
    return {"message": f"Synced {created} accounts from Odoo", "count": created}


@router.post("/odoo/sync-invoices")
async def sync_odoo_invoices(body: OdooConnectRequest, user: CurrentUser) -> dict:
    """Fetch invoices from Odoo for review."""
    from app.services.integrations.odoo import OdooClient, OdooConfig

    config = OdooConfig(url=body.url, db=body.db, username=body.username, password=body.password)
    client = OdooClient(config)
    client.authenticate()

    customer_invoices = client.get_invoices("out_invoice", limit=50)
    vendor_invoices = client.get_invoices("in_invoice", limit=50)

    return {
        "customer_invoices": len(customer_invoices),
        "vendor_invoices": len(vendor_invoices),
        "invoices": customer_invoices + vendor_invoices,
    }


# ── Saga C ──


@router.get("/saga/template")
async def get_saga_template() -> dict:
    """Get a Saga C CSV import template with example data."""
    csv_content = generate_saga_import_template()
    return {"template": csv_content, "format": "CSV (semicolon-delimited)", "encoding": "UTF-8"}


@router.post("/saga/import")
async def import_from_saga(file: UploadFile, user: CurrentUser) -> dict:
    """Import transactions from a Saga C CSV export file."""
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="File must be a CSV file")

    content = await file.read()
    csv_text = content.decode("utf-8")
    transactions = import_saga_csv_transactions(csv_text)

    return {
        "message": f"Parsed {len(transactions)} transactions from Saga C export",
        "count": len(transactions),
        "transactions": [
            {
                "type": t.document_type.value,
                "number": t.document_number,
                "date": t.document_date.isoformat(),
                "partner": t.partner_name,
                "debit_account": t.account_debit,
                "credit_account": t.account_credit,
                "amount": str(t.amount),
                "tva": str(t.tva_amount),
            }
            for t in transactions
        ],
    }


@router.post("/saga/export")
async def export_to_saga(user: CurrentUser, db: DbSession) -> dict:
    """Export platform transactions to Saga C CSV format.

    In production, this would query the platform's transactions
    and convert them to Saga format.
    """
    # Placeholder - in production, query and convert real transactions
    return {
        "message": "Export generated",
        "format": "Saga C CSV",
        "note": "Connect transactions to generate a real Saga export",
    }
