from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class BalanceSheetLine(BaseModel):
    account_code: str
    account_name: str
    balance: Decimal


class BalanceSheetReport(BaseModel):
    as_of: date
    assets: list[BalanceSheetLine]
    liabilities: list[BalanceSheetLine]
    equity: list[BalanceSheetLine]
    total_assets: Decimal
    total_liabilities: Decimal
    total_equity: Decimal


class IncomeStatementLine(BaseModel):
    account_code: str
    account_name: str
    amount: Decimal


class IncomeStatementReport(BaseModel):
    start_date: date
    end_date: date
    revenue: list[IncomeStatementLine]
    expenses: list[IncomeStatementLine]
    total_revenue: Decimal
    total_expenses: Decimal
    net_income: Decimal


class ForecastPoint(BaseModel):
    date: date
    predicted_value: Decimal
    lower_bound: Decimal
    upper_bound: Decimal


class CashFlowForecast(BaseModel):
    metric: str
    historical_start: date
    forecast_start: date
    forecast_end: date
    data_points: list[ForecastPoint]
