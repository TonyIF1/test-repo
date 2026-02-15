from decimal import Decimal

from pydantic import BaseModel


class AccountCreate(BaseModel):
    code: str
    name: str
    account_type: str  # asset, liability, equity, revenue, expense
    parent_id: int | None = None


class AccountResponse(BaseModel):
    id: int
    code: str
    name: str
    account_type: str
    parent_id: int | None
    balance: Decimal
    is_active: bool

    model_config = {"from_attributes": True}
