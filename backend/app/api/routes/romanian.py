"""Romanian accounting specific API routes.

Handles TVA calculations, salary calculations, e-Factura generation,
D394 declarations, and chart of accounts setup.
"""

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.core.deps import CurrentUser, DbSession
from app.models.account import Account
from app.services.romanian.chart_of_accounts import get_default_accounts
from app.services.romanian.tax import (
    TVACalculation,
    SalaryCalculation,
    calculate_micro_tax,
    calculate_profit_tax,
    calculate_salary,
    calculate_tva,
    calculate_tva_from_gross,
)

router = APIRouter(prefix="/ro", tags=["romanian"])


# ── TVA Calculations ──


class TVARequest(BaseModel):
    amount: Decimal
    rate: Decimal = Decimal("0.19")
    from_gross: bool = False


class TVAResponse(BaseModel):
    net_amount: Decimal
    tva_rate: Decimal
    tva_amount: Decimal
    gross_amount: Decimal


@router.post("/tva/calculate", response_model=TVAResponse)
async def calc_tva(body: TVARequest) -> TVAResponse:
    if body.from_gross:
        result = calculate_tva_from_gross(body.amount, body.rate)
    else:
        result = calculate_tva(body.amount, body.rate)
    return TVAResponse(
        net_amount=result.net_amount,
        tva_rate=result.tva_rate,
        tva_amount=result.tva_amount,
        gross_amount=result.gross_amount,
    )


# ── Salary Calculations ──


class SalaryRequest(BaseModel):
    gross_salary: Decimal


class SalaryResponse(BaseModel):
    gross_salary: Decimal
    cas_employee: Decimal
    cass_employee: Decimal
    income_tax: Decimal
    net_salary: Decimal
    cam_employer: Decimal
    total_employer_cost: Decimal


@router.post("/salary/calculate", response_model=SalaryResponse)
async def calc_salary(body: SalaryRequest) -> SalaryResponse:
    result = calculate_salary(body.gross_salary)
    return SalaryResponse(
        gross_salary=result.gross_salary,
        cas_employee=result.cas_employee,
        cass_employee=result.cass_employee,
        income_tax=result.income_tax,
        net_salary=result.net_salary,
        cam_employer=result.cam_employer,
        total_employer_cost=result.total_employer_cost,
    )


# ── Tax Calculations ──


class ProfitTaxRequest(BaseModel):
    taxable_profit: Decimal


class MicroTaxRequest(BaseModel):
    revenue: Decimal
    has_employees: bool


class TaxResponse(BaseModel):
    tax_amount: Decimal
    rate_applied: Decimal


@router.post("/tax/profit", response_model=TaxResponse)
async def calc_profit_tax(body: ProfitTaxRequest) -> TaxResponse:
    tax = calculate_profit_tax(body.taxable_profit)
    return TaxResponse(tax_amount=tax, rate_applied=Decimal("0.16"))


@router.post("/tax/micro", response_model=TaxResponse)
async def calc_micro_tax(body: MicroTaxRequest) -> TaxResponse:
    tax = calculate_micro_tax(body.revenue, body.has_employees)
    rate = Decimal("0.01") if body.has_employees else Decimal("0.03")
    return TaxResponse(tax_amount=tax, rate_applied=rate)


# ── Chart of Accounts Setup ──


@router.post("/accounts/seed-romanian")
async def seed_romanian_accounts(db: DbSession, user: CurrentUser) -> dict:
    """Seed the organization's chart of accounts with the standard Romanian plan."""
    if not user.organization_id:
        raise HTTPException(status_code=400, detail="User must belong to an organization")

    accounts = get_default_accounts()
    created = 0
    for acc in accounts:
        db.add(Account(
            organization_id=user.organization_id,
            code=acc["code"],
            name=acc["name"],
            account_type=acc["type"],
        ))
        created += 1

    await db.commit()
    return {"message": f"Created {created} Romanian accounts", "count": created}
