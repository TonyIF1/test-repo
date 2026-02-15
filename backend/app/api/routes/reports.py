from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession
from app.models.account import Account
from app.schemas.reports import (
    BalanceSheetLine,
    BalanceSheetReport,
    CashFlowForecast,
    IncomeStatementLine,
    IncomeStatementReport,
)
from app.services.ai.forecaster import generate_cash_flow_forecast

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/balance-sheet", response_model=BalanceSheetReport)
async def balance_sheet(
    db: DbSession,
    user: CurrentUser,
    as_of: date = Query(default_factory=date.today),
) -> BalanceSheetReport:
    result = await db.execute(
        select(Account)
        .where(Account.organization_id == user.organization_id, Account.is_active.is_(True))
        .order_by(Account.code)
    )
    accounts = list(result.scalars())

    assets = [BalanceSheetLine(account_code=a.code, account_name=a.name, balance=a.balance) for a in accounts if a.account_type == "asset"]
    liabilities = [BalanceSheetLine(account_code=a.code, account_name=a.name, balance=a.balance) for a in accounts if a.account_type == "liability"]
    equity = [BalanceSheetLine(account_code=a.code, account_name=a.name, balance=a.balance) for a in accounts if a.account_type == "equity"]

    return BalanceSheetReport(
        as_of=as_of,
        assets=assets,
        liabilities=liabilities,
        equity=equity,
        total_assets=sum(a.balance for a in assets),
        total_liabilities=sum(a.balance for a in liabilities),
        total_equity=sum(a.balance for a in equity),
    )


@router.get("/income-statement", response_model=IncomeStatementReport)
async def income_statement(
    db: DbSession,
    user: CurrentUser,
    start_date: date = Query(...),
    end_date: date = Query(...),
) -> IncomeStatementReport:
    result = await db.execute(
        select(Account)
        .where(Account.organization_id == user.organization_id, Account.is_active.is_(True))
        .order_by(Account.code)
    )
    accounts = list(result.scalars())

    revenue = [IncomeStatementLine(account_code=a.code, account_name=a.name, amount=a.balance) for a in accounts if a.account_type == "revenue"]
    expenses = [IncomeStatementLine(account_code=a.code, account_name=a.name, amount=a.balance) for a in accounts if a.account_type == "expense"]

    total_revenue = sum(r.amount for r in revenue)
    total_expenses = sum(e.amount for e in expenses)

    return IncomeStatementReport(
        start_date=start_date,
        end_date=end_date,
        revenue=revenue,
        expenses=expenses,
        total_revenue=total_revenue,
        total_expenses=total_expenses,
        net_income=total_revenue - total_expenses,
    )


@router.get("/cash-flow-forecast", response_model=CashFlowForecast)
async def cash_flow_forecast(
    db: DbSession,
    user: CurrentUser,
    months_ahead: int = Query(6, ge=1, le=24),
) -> CashFlowForecast:
    return await generate_cash_flow_forecast(db, user.organization_id, months_ahead)
