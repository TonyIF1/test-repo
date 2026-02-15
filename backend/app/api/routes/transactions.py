from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.models.transaction import JournalEntry, Transaction
from app.schemas.transaction import TransactionCategorizeResponse, TransactionCreate, TransactionResponse
from app.services.ai.categorizer import categorize_transaction

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionResponse])
async def list_transactions(
    db: DbSession,
    user: CurrentUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
) -> list[TransactionResponse]:
    query = (
        select(Transaction)
        .options(selectinload(Transaction.entries))
        .where(Transaction.organization_id == user.organization_id)
        .order_by(Transaction.date.desc())
        .offset(skip)
        .limit(limit)
    )
    if status_filter:
        query = query.where(Transaction.status == status_filter)
    result = await db.execute(query)
    return [TransactionResponse.model_validate(t) for t in result.scalars()]


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    body: TransactionCreate, db: DbSession, user: CurrentUser
) -> TransactionResponse:
    # Validate double-entry: total debits must equal total credits
    total_debits = sum(e.debit for e in body.entries)
    total_credits = sum(e.credit for e in body.entries)
    if total_debits != total_credits:
        raise HTTPException(
            status_code=400,
            detail=f"Debits ({total_debits}) must equal credits ({total_credits})",
        )

    txn = Transaction(
        organization_id=user.organization_id,
        date=body.date,
        description=body.description,
        reference=body.reference,
        notes=body.notes,
    )
    for entry in body.entries:
        txn.entries.append(
            JournalEntry(account_id=entry.account_id, debit=entry.debit, credit=entry.credit)
        )
    db.add(txn)
    await db.commit()

    # Reload with entries
    result = await db.execute(
        select(Transaction).options(selectinload(Transaction.entries)).where(Transaction.id == txn.id)
    )
    txn = result.scalar_one()
    return TransactionResponse.model_validate(txn)


@router.post("/{transaction_id}/categorize", response_model=TransactionCategorizeResponse)
async def ai_categorize(transaction_id: int, db: DbSession, user: CurrentUser) -> TransactionCategorizeResponse:
    result = await db.execute(
        select(Transaction)
        .options(selectinload(Transaction.entries))
        .where(Transaction.id == transaction_id, Transaction.organization_id == user.organization_id)
    )
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    category, confidence, reasoning = await categorize_transaction(txn)
    txn.category = category
    txn.ai_confidence = confidence
    await db.commit()

    return TransactionCategorizeResponse(
        transaction_id=txn.id, category=category, confidence=confidence, reasoning=reasoning
    )
