"""Saga C integration for Romanian accounting.

Saga C (by Saga Software) is one of the most popular accounting software
packages in Romania. This module handles import/export of data between
the AI platform and Saga C, using Saga's file-based exchange formats.

Saga C uses specific file formats:
- .dbf (dBASE) files for data storage
- XML export/import for certain operations
- CSV for batch operations
"""

import csv
import io
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class SagaDocumentType(str, Enum):
    """Saga C document types."""
    FACTURA_EMISA = "FE"  # Customer invoice
    FACTURA_PRIMITA = "FP"  # Vendor invoice
    NOTA_CONTABILA = "NC"  # Journal entry
    CHITANTA = "CH"  # Cash receipt
    EXTRAS_BANCA = "EB"  # Bank statement
    BON_CONSUM = "BC"  # Consumption voucher
    NOTA_RECEPTIE = "NR"  # Goods receipt note
    DISPOZITIE_PLATA = "DP"  # Payment order
    STAT_SALARII = "SS"  # Payroll


class SagaJournalType(str, Enum):
    """Saga C journal types (jurnale)."""
    VANZARI = "V"  # Sales journal
    CUMPARARI = "C"  # Purchases journal
    BANCA = "B"  # Bank journal
    CASA = "K"  # Cash journal
    DIVERSE = "D"  # Miscellaneous journal


@dataclass
class SagaTransaction:
    """A Saga C compatible transaction record."""
    document_type: SagaDocumentType
    document_number: str
    document_date: date
    partner_code: str
    partner_name: str
    partner_cui: str
    description: str
    account_debit: str  # Romanian account code (e.g., "411")
    account_credit: str  # Romanian account code (e.g., "707")
    amount: Decimal
    tva_amount: Decimal = Decimal("0")
    tva_rate: Decimal = Decimal("0.19")
    currency: str = "RON"
    exchange_rate: Decimal = Decimal("1.0")
    journal_type: SagaJournalType = SagaJournalType.DIVERSE


@dataclass
class SagaPartner:
    """A Saga C compatible partner (client/supplier) record."""
    code: str
    name: str
    cui: str  # CUI / CIF
    reg_com: str  # Nr. Registrul Comertului
    address: str
    city: str
    county: str
    country: str = "RO"
    bank_account: str = ""
    bank_name: str = ""
    is_client: bool = True
    is_supplier: bool = False


def export_transactions_to_saga_csv(transactions: list[SagaTransaction]) -> str:
    """Export transactions in Saga C CSV import format.

    Saga C expects a specific CSV structure for batch import of
    note contabile (journal entries).
    """
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")

    # Header row matching Saga C import format
    writer.writerow([
        "TipDoc", "NrDoc", "DataDoc", "CodPartener", "DenPartener",
        "CUIPartener", "Explicatie", "ContDebit", "ContCredit",
        "Suma", "SumaTVA", "CotaTVA", "Moneda", "CursValutar", "Jurnal",
    ])

    for txn in transactions:
        writer.writerow([
            txn.document_type.value,
            txn.document_number,
            txn.document_date.strftime("%d.%m.%Y"),  # Romanian date format DD.MM.YYYY
            txn.partner_code,
            txn.partner_name,
            txn.partner_cui,
            txn.description,
            txn.account_debit,
            txn.account_credit,
            str(txn.amount),
            str(txn.tva_amount),
            str(int(txn.tva_rate * 100)),
            txn.currency,
            str(txn.exchange_rate),
            txn.journal_type.value,
        ])

    return output.getvalue()


def export_partners_to_saga_csv(partners: list[SagaPartner]) -> str:
    """Export partners in Saga C CSV import format."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")

    writer.writerow([
        "Cod", "Denumire", "CUI", "RegCom", "Adresa", "Localitate",
        "Judet", "Tara", "ContBanca", "Banca", "Client", "Furnizor",
    ])

    for p in partners:
        writer.writerow([
            p.code, p.name, p.cui, p.reg_com, p.address, p.city,
            p.county, p.country, p.bank_account, p.bank_name,
            "1" if p.is_client else "0",
            "1" if p.is_supplier else "0",
        ])

    return output.getvalue()


def import_saga_csv_transactions(csv_content: str) -> list[SagaTransaction]:
    """Parse a Saga C CSV export into SagaTransaction objects."""
    reader = csv.DictReader(io.StringIO(csv_content), delimiter=";")
    transactions = []

    for row in reader:
        try:
            txn = SagaTransaction(
                document_type=SagaDocumentType(row.get("TipDoc", "NC")),
                document_number=row.get("NrDoc", ""),
                document_date=_parse_ro_date(row.get("DataDoc", "")),
                partner_code=row.get("CodPartener", ""),
                partner_name=row.get("DenPartener", ""),
                partner_cui=row.get("CUIPartener", ""),
                description=row.get("Explicatie", ""),
                account_debit=row.get("ContDebit", ""),
                account_credit=row.get("ContCredit", ""),
                amount=Decimal(row.get("Suma", "0").replace(",", ".")),
                tva_amount=Decimal(row.get("SumaTVA", "0").replace(",", ".")),
                tva_rate=Decimal(row.get("CotaTVA", "19")) / 100,
                currency=row.get("Moneda", "RON"),
                exchange_rate=Decimal(row.get("CursValutar", "1").replace(",", ".")),
                journal_type=SagaJournalType(row.get("Jurnal", "D")),
            )
            transactions.append(txn)
        except (ValueError, KeyError):
            continue  # Skip malformed rows

    return transactions


def _parse_ro_date(date_str: str) -> date:
    """Parse Romanian format date DD.MM.YYYY."""
    parts = date_str.strip().split(".")
    if len(parts) == 3:
        return date(int(parts[2]), int(parts[1]), int(parts[0]))
    raise ValueError(f"Invalid Romanian date format: {date_str}")


def generate_saga_import_template() -> str:
    """Generate an empty Saga C import template with headers and example data."""
    example = SagaTransaction(
        document_type=SagaDocumentType.FACTURA_EMISA,
        document_number="FE-001",
        document_date=date.today(),
        partner_code="C001",
        partner_name="SC Exemplu SRL",
        partner_cui="RO12345678",
        description="Servicii consultanta IT",
        account_debit="411",
        account_credit="704",
        amount=Decimal("1000.00"),
        tva_amount=Decimal("190.00"),
        tva_rate=Decimal("0.19"),
        journal_type=SagaJournalType.VANZARI,
    )
    return export_transactions_to_saga_csv([example])
