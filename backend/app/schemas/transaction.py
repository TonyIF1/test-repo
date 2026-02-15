from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class JournalEntryCreate(BaseModel):
    account_id: int
    debit: Decimal = Decimal("0.00")
    credit: Decimal = Decimal("0.00")


class JournalEntryResponse(BaseModel):
    id: int
    account_id: int
    debit: Decimal
    credit: Decimal

    model_config = {"from_attributes": True}


class TransactionCreate(BaseModel):
    date: date
    description: str
    reference: str | None = None
    notes: str | None = None
    entries: list[JournalEntryCreate]


class TransactionResponse(BaseModel):
    id: int
    date: date
    description: str
    reference: str | None
    status: str
    category: str | None
    ai_confidence: float | None
    notes: str | None
    entries: list[JournalEntryResponse]

    model_config = {"from_attributes": True}


class TransactionCategorizeResponse(BaseModel):
    transaction_id: int
    category: str
    confidence: float
    reasoning: str
