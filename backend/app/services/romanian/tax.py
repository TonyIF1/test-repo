"""Romanian tax calculations and compliance rules.

Based on Romanian Fiscal Code (Codul Fiscal) - updated for 2024/2025 rules.
"""

from dataclasses import dataclass
from decimal import Decimal


# Romanian VAT rates
TVA_STANDARD = Decimal("0.19")  # 19% standard rate
TVA_REDUCED_9 = Decimal("0.09")  # 9% - food, hotels, restaurants, water
TVA_REDUCED_5 = Decimal("0.05")  # 5% - housing (social), books, cultural events

# Income tax rates
IMPOZIT_PROFIT = Decimal("0.16")  # 16% corporate income tax (impozit pe profit)
IMPOZIT_MICRO_1 = Decimal("0.01")  # 1% micro-enterprise with employees
IMPOZIT_MICRO_3 = Decimal("0.03")  # 3% micro-enterprise without employees
IMPOZIT_VENIT_SALARII = Decimal("0.10")  # 10% personal income tax on salaries

# Social contributions (CAS, CASS)
CAS_EMPLOYEE = Decimal("0.25")  # 25% pension contribution (employee)
CASS_EMPLOYEE = Decimal("0.10")  # 10% health insurance (employee)
CAM_EMPLOYER = Decimal("0.0225")  # 2.25% labor insurance (employer)

# Micro-enterprise thresholds
MICRO_REVENUE_THRESHOLD = Decimal("500000")  # EUR equivalent
MICRO_REVENUE_THRESHOLD_RON = Decimal("2500000")  # approximate RON


@dataclass
class TVACalculation:
    net_amount: Decimal
    tva_rate: Decimal
    tva_amount: Decimal
    gross_amount: Decimal


@dataclass
class SalaryCalculation:
    gross_salary: Decimal
    cas_employee: Decimal  # pension
    cass_employee: Decimal  # health
    income_tax: Decimal
    net_salary: Decimal
    cam_employer: Decimal  # employer cost
    total_employer_cost: Decimal


def calculate_tva(net_amount: Decimal, rate: Decimal = TVA_STANDARD) -> TVACalculation:
    """Calculate Romanian TVA (VAT) for a given net amount."""
    tva_amount = (net_amount * rate).quantize(Decimal("0.01"))
    return TVACalculation(
        net_amount=net_amount,
        tva_rate=rate,
        tva_amount=tva_amount,
        gross_amount=net_amount + tva_amount,
    )


def calculate_tva_from_gross(gross_amount: Decimal, rate: Decimal = TVA_STANDARD) -> TVACalculation:
    """Extract TVA from a gross (TVA-inclusive) amount."""
    net_amount = (gross_amount / (1 + rate)).quantize(Decimal("0.01"))
    tva_amount = gross_amount - net_amount
    return TVACalculation(
        net_amount=net_amount,
        tva_rate=rate,
        tva_amount=tva_amount,
        gross_amount=gross_amount,
    )


def calculate_salary(gross_salary: Decimal) -> SalaryCalculation:
    """Calculate Romanian net salary from gross, including all contributions.

    Standard 2024/2025 calculation for a normal employment contract.
    """
    cas = (gross_salary * CAS_EMPLOYEE).quantize(Decimal("0.01"))
    cass = (gross_salary * CASS_EMPLOYEE).quantize(Decimal("0.01"))
    taxable_income = gross_salary - cas - cass
    income_tax = (taxable_income * IMPOZIT_VENIT_SALARII).quantize(Decimal("0.01"))
    net_salary = gross_salary - cas - cass - income_tax
    cam = (gross_salary * CAM_EMPLOYER).quantize(Decimal("0.01"))

    return SalaryCalculation(
        gross_salary=gross_salary,
        cas_employee=cas,
        cass_employee=cass,
        income_tax=income_tax,
        net_salary=net_salary,
        cam_employer=cam,
        total_employer_cost=gross_salary + cam,
    )


def get_micro_tax_rate(has_employees: bool) -> Decimal:
    """Get micro-enterprise tax rate based on whether the company has employees."""
    return IMPOZIT_MICRO_1 if has_employees else IMPOZIT_MICRO_3


def calculate_profit_tax(taxable_profit: Decimal) -> Decimal:
    """Calculate corporate income tax (impozit pe profit) - standard 16%."""
    if taxable_profit <= 0:
        return Decimal("0.00")
    return (taxable_profit * IMPOZIT_PROFIT).quantize(Decimal("0.01"))


def calculate_micro_tax(revenue: Decimal, has_employees: bool) -> Decimal:
    """Calculate micro-enterprise tax (impozit pe venitul microintreprinderilor)."""
    rate = get_micro_tax_rate(has_employees)
    return (revenue * rate).quantize(Decimal("0.01"))
