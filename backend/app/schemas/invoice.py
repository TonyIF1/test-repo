from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class InvoiceLineItemCreate(BaseModel):
    description: str
    quantity: Decimal
    unit_price: Decimal


class InvoiceLineItemResponse(BaseModel):
    id: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal

    model_config = {"from_attributes": True}


class InvoiceCreate(BaseModel):
    invoice_type: str  # payable, receivable
    counterparty_name: str
    counterparty_email: str | None = None
    issue_date: date
    due_date: date
    notes: str | None = None
    line_items: list[InvoiceLineItemCreate]


class InvoiceResponse(BaseModel):
    id: int
    invoice_number: str
    invoice_type: str
    counterparty_name: str
    counterparty_email: str | None
    issue_date: date
    due_date: date
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    status: str
    notes: str | None
    line_items: list[InvoiceLineItemResponse]

    model_config = {"from_attributes": True}
