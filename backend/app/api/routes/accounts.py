from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession
from app.models.account import Account
from app.schemas.account import AccountCreate, AccountResponse

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountResponse])
async def list_accounts(db: DbSession, user: CurrentUser) -> list[AccountResponse]:
    result = await db.execute(
        select(Account)
        .where(Account.organization_id == user.organization_id)
        .order_by(Account.code)
    )
    return [AccountResponse.model_validate(a) for a in result.scalars()]


@router.post("", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(body: AccountCreate, db: DbSession, user: CurrentUser) -> AccountResponse:
    account = Account(
        organization_id=user.organization_id,
        code=body.code,
        name=body.name,
        account_type=body.account_type,
        parent_id=body.parent_id,
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return AccountResponse.model_validate(account)


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(account_id: int, db: DbSession, user: CurrentUser) -> AccountResponse:
    account = await db.get(Account, account_id)
    if not account or account.organization_id != user.organization_id:
        raise HTTPException(status_code=404, detail="Account not found")
    return AccountResponse.model_validate(account)
