"""Declaratia 394 - Romanian VAT summary declaration.

D394 is a quarterly/monthly declaration reporting all purchase and sales
invoices to ANAF, cross-referencing TVA amounts.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass
class D394Entry:
    """A single line in the D394 declaration."""
    partner_cui: str
    partner_name: str
    invoice_number: str
    invoice_date: date
    taxable_base: Decimal
    tva_amount: Decimal
    tva_rate: Decimal
    document_type: str = "F"  # F=factura, B=bon fiscal, A=aviz


@dataclass
class D394Declaration:
    """Full D394 declaration structure."""
    company_cui: str
    company_name: str
    period_year: int
    period_month: int  # or quarter
    is_monthly: bool = True  # True for monthly TVA payers

    # Sectiunea I - Livrari de bunuri/prestari de servicii (Sales)
    sales: list[D394Entry] = field(default_factory=list)
    # Sectiunea II - Achizitii de bunuri/prestari de servicii (Purchases)
    purchases: list[D394Entry] = field(default_factory=list)

    @property
    def total_sales_base(self) -> Decimal:
        return sum(e.taxable_base for e in self.sales)

    @property
    def total_sales_tva(self) -> Decimal:
        return sum(e.tva_amount for e in self.sales)

    @property
    def total_purchases_base(self) -> Decimal:
        return sum(e.taxable_base for e in self.purchases)

    @property
    def total_purchases_tva(self) -> Decimal:
        return sum(e.tva_amount for e in self.purchases)

    @property
    def tva_de_plata(self) -> Decimal:
        """TVA de plata = TVA colectata - TVA deductibila."""
        return self.total_sales_tva - self.total_purchases_tva

    def generate_xml(self) -> str:
        """Generate D394 XML for ANAF submission."""
        period = f"{self.period_year}-{self.period_month:02d}"
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<declaratie394 cui="{self.company_cui}" denumire="{self.company_name}" '
            f'an="{self.period_year}" luna="{self.period_month}" '
            f'tip_decl="L" format="xml">',
        ]

        # Sales section
        lines.append("  <sectiuneI>")
        for entry in self.sales:
            lines.append(
                f'    <op tip="{entry.document_type}" cui_partener="{entry.partner_cui}" '
                f'den_partener="{entry.partner_name}" nr_doc="{entry.invoice_number}" '
                f'data_doc="{entry.invoice_date.isoformat()}" '
                f'baza="{entry.taxable_base}" tva="{entry.tva_amount}" '
                f'cota="{int(entry.tva_rate * 100)}"/>'
            )
        lines.append("  </sectiuneI>")

        # Purchases section
        lines.append("  <sectiuneII>")
        for entry in self.purchases:
            lines.append(
                f'    <op tip="{entry.document_type}" cui_partener="{entry.partner_cui}" '
                f'den_partener="{entry.partner_name}" nr_doc="{entry.invoice_number}" '
                f'data_doc="{entry.invoice_date.isoformat()}" '
                f'baza="{entry.taxable_base}" tva="{entry.tva_amount}" '
                f'cota="{int(entry.tva_rate * 100)}"/>'
            )
        lines.append("  </sectiuneII>")

        # Summary
        lines.append("  <rezumat>")
        lines.append(f'    <total_baza_livrari="{self.total_sales_base}"/>')
        lines.append(f'    <total_tva_livrari="{self.total_sales_tva}"/>')
        lines.append(f'    <total_baza_achizitii="{self.total_purchases_base}"/>')
        lines.append(f'    <total_tva_achizitii="{self.total_purchases_tva}"/>')
        lines.append(f'    <tva_de_plata="{self.tva_de_plata}"/>')
        lines.append("  </rezumat>")

        lines.append("</declaratie394>")
        return "\n".join(lines)
