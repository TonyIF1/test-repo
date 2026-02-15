import uuid
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.models.invoice import Invoice, InvoiceLineItem
from app.schemas.invoice import InvoiceCreate, InvoiceResponse

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("", response_model=list[InvoiceResponse])
async def list_invoices(db: DbSession, user: CurrentUser) -> list[InvoiceResponse]:
    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.line_items))
        .where(Invoice.organization_id == user.organization_id)
        .order_by(Invoice.issue_date.desc())
    )
    return [InvoiceResponse.model_validate(inv) for inv in result.scalars()]


@router.post("", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(body: InvoiceCreate, db: DbSession, user: CurrentUser) -> InvoiceResponse:
    subtotal = sum(item.quantity * item.unit_price for item in body.line_items)
    tax_amount = Decimal("0.00")  # Tax calculation can be customized
    total = subtotal + tax_amount

    invoice = Invoice(
        organization_id=user.organization_id,
        invoice_number=f"INV-{uuid.uuid4().hex[:8].upper()}",
        invoice_type=body.invoice_type,
        counterparty_name=body.counterparty_name,
        counterparty_email=body.counterparty_email,
        issue_date=body.issue_date,
        due_date=body.due_date,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total=total,
        notes=body.notes,
    )
    for item in body.line_items:
        invoice.line_items.append(
            InvoiceLineItem(
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                amount=item.quantity * item.unit_price,
            )
        )
    db.add(invoice)
    await db.commit()

    result = await db.execute(
        select(Invoice).options(selectinload(Invoice.line_items)).where(Invoice.id == invoice.id)
    )
    invoice = result.scalar_one()
    return InvoiceResponse.model_validate(invoice)


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(invoice_id: int, db: DbSession, user: CurrentUser) -> InvoiceResponse:
    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.line_items))
        .where(Invoice.id == invoice_id, Invoice.organization_id == user.organization_id)
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return InvoiceResponse.model_validate(invoice)


@router.patch("/{invoice_id}/status")
async def update_invoice_status(
    invoice_id: int, new_status: str, db: DbSession, user: CurrentUser
) -> InvoiceResponse:
    result = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.line_items))
        .where(Invoice.id == invoice_id, Invoice.organization_id == user.organization_id)
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    valid_statuses = {"draft", "sent", "paid", "overdue", "void"}
    if new_status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")

    invoice.status = new_status
    await db.commit()
    await db.refresh(invoice)
    return InvoiceResponse.model_validate(invoice)
