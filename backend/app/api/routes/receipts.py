import os
import uuid

from fastapi import APIRouter, HTTPException, UploadFile, status
from sqlalchemy import select

from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.models.receipt import Receipt
from app.services.ai.ocr import extract_receipt_data

router = APIRouter(prefix="/receipts", tags=["receipts"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_receipt(file: UploadFile, db: DbSession, user: CurrentUser) -> dict:
    if not file.content_type or not file.content_type.startswith(("image/", "application/pdf")):
        raise HTTPException(status_code=400, detail="File must be an image or PDF")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or "upload")[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, stored_name)

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large")

    with open(file_path, "wb") as f:
        f.write(content)

    receipt = Receipt(
        organization_id=user.organization_id,
        file_path=file_path,
        original_filename=file.filename or "upload",
        mime_type=file.content_type or "application/octet-stream",
    )
    db.add(receipt)
    await db.commit()
    await db.refresh(receipt)

    # Trigger AI extraction (in production this would be a background task)
    try:
        extracted = await extract_receipt_data(file_path)
        receipt.vendor_name = extracted.get("vendor_name")
        receipt.total_amount = extracted.get("total_amount")
        receipt.currency = extracted.get("currency", "USD")
        receipt.receipt_date = extracted.get("date")
        receipt.extracted_text = extracted.get("raw_text")
        receipt.category = extracted.get("category")
        receipt.ai_confidence = extracted.get("confidence")
        receipt.status = "extracted"
        await db.commit()
    except Exception:
        receipt.status = "processing"
        await db.commit()

    return {
        "id": receipt.id,
        "status": receipt.status,
        "vendor_name": receipt.vendor_name,
        "total_amount": str(receipt.total_amount) if receipt.total_amount else None,
        "category": receipt.category,
    }


@router.get("")
async def list_receipts(db: DbSession, user: CurrentUser) -> list[dict]:
    result = await db.execute(
        select(Receipt)
        .where(Receipt.organization_id == user.organization_id)
        .order_by(Receipt.created_at.desc())
    )
    return [
        {
            "id": r.id,
            "original_filename": r.original_filename,
            "vendor_name": r.vendor_name,
            "total_amount": str(r.total_amount) if r.total_amount else None,
            "category": r.category,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in result.scalars()
    ]
