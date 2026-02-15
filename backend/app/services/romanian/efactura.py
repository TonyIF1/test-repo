"""Romanian e-Factura integration (SPV/ANAF electronic invoicing system).

Romania mandates e-Factura for B2B transactions through the ANAF SPV system.
This module handles XML generation in UBL 2.1 format and ANAF API communication.
"""

import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal
from enum import Enum


class EFacturaStatus(str, Enum):
    DRAFT = "draft"
    GENERATED = "generated"
    UPLOADED = "uploaded"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


ANAF_EFACTURA_API_BASE = "https://api.anaf.ro/prod/FCTEL/rest"
ANAF_EFACTURA_API_TEST = "https://api.anaf.ro/test/FCTEL/rest"


def generate_ubl_xml(
    invoice_number: str,
    issue_date: date,
    due_date: date,
    supplier_name: str,
    supplier_cui: str,  # CUI = Cod Unic de Inregistrare
    supplier_reg_com: str,  # J40/1234/2020
    supplier_address: str,
    supplier_city: str,
    supplier_county: str,
    buyer_name: str,
    buyer_cui: str,
    buyer_address: str,
    buyer_city: str,
    buyer_county: str,
    line_items: list[dict],
    currency: str = "RON",
    tva_rate: Decimal = Decimal("0.19"),
) -> str:
    """Generate a UBL 2.1 XML for Romanian e-Factura.

    line_items: list of dicts with keys: description, quantity, unit_price, tva_rate (optional)
    """
    ns = {
        "": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
        "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
        "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    }

    root = ET.Element("Invoice", xmlns=ns[""])
    for prefix, uri in ns.items():
        if prefix:
            root.set(f"xmlns:{prefix}", uri)

    # Header
    ET.SubElement(root, "cbc:UBLVersionID").text = "2.1"
    ET.SubElement(root, "cbc:CustomizationID").text = (
        "urn:cen.eu:en16931:2017#compliant#urn:efactura.mfinante.ro:CIUS-RO:1.0.1"
    )
    ET.SubElement(root, "cbc:ID").text = invoice_number
    ET.SubElement(root, "cbc:IssueDate").text = issue_date.isoformat()
    ET.SubElement(root, "cbc:DueDate").text = due_date.isoformat()
    ET.SubElement(root, "cbc:InvoiceTypeCode").text = "380"  # Commercial invoice
    ET.SubElement(root, "cbc:DocumentCurrencyCode").text = currency

    # Supplier (AccountingSupplierParty)
    supplier_party = ET.SubElement(root, "cac:AccountingSupplierParty")
    party = ET.SubElement(supplier_party, "cac:Party")
    party_name = ET.SubElement(party, "cac:PartyName")
    ET.SubElement(party_name, "cbc:Name").text = supplier_name

    postal = ET.SubElement(party, "cac:PostalAddress")
    ET.SubElement(postal, "cbc:StreetName").text = supplier_address
    ET.SubElement(postal, "cbc:CityName").text = supplier_city
    ET.SubElement(postal, "cbc:CountrySubentity").text = supplier_county
    country = ET.SubElement(postal, "cac:Country")
    ET.SubElement(country, "cbc:IdentificationCode").text = "RO"

    tax_scheme = ET.SubElement(party, "cac:PartyTaxScheme")
    ET.SubElement(tax_scheme, "cbc:CompanyID").text = f"RO{supplier_cui}"
    scheme = ET.SubElement(tax_scheme, "cac:TaxScheme")
    ET.SubElement(scheme, "cbc:ID").text = "VAT"

    legal = ET.SubElement(party, "cac:PartyLegalEntity")
    ET.SubElement(legal, "cbc:RegistrationName").text = supplier_name
    ET.SubElement(legal, "cbc:CompanyID").text = supplier_reg_com

    # Buyer (AccountingCustomerParty)
    buyer_party = ET.SubElement(root, "cac:AccountingCustomerParty")
    b_party = ET.SubElement(buyer_party, "cac:Party")
    b_name = ET.SubElement(b_party, "cac:PartyName")
    ET.SubElement(b_name, "cbc:Name").text = buyer_name

    b_postal = ET.SubElement(b_party, "cac:PostalAddress")
    ET.SubElement(b_postal, "cbc:StreetName").text = buyer_address
    ET.SubElement(b_postal, "cbc:CityName").text = buyer_city
    ET.SubElement(b_postal, "cbc:CountrySubentity").text = buyer_county
    b_country = ET.SubElement(b_postal, "cac:Country")
    ET.SubElement(b_country, "cbc:IdentificationCode").text = "RO"

    b_tax = ET.SubElement(b_party, "cac:PartyTaxScheme")
    ET.SubElement(b_tax, "cbc:CompanyID").text = f"RO{buyer_cui}"
    b_scheme = ET.SubElement(b_tax, "cac:TaxScheme")
    ET.SubElement(b_scheme, "cbc:ID").text = "VAT"

    # Calculate totals
    total_net = Decimal("0")
    total_tva = Decimal("0")
    for item in line_items:
        qty = Decimal(str(item["quantity"]))
        price = Decimal(str(item["unit_price"]))
        item_rate = Decimal(str(item.get("tva_rate", tva_rate)))
        line_net = qty * price
        line_tva = (line_net * item_rate).quantize(Decimal("0.01"))
        total_net += line_net
        total_tva += line_tva

    total_gross = total_net + total_tva

    # Tax total
    tax_total = ET.SubElement(root, "cac:TaxTotal")
    tax_amt = ET.SubElement(tax_total, "cbc:TaxAmount", currencyID=currency)
    tax_amt.text = str(total_tva.quantize(Decimal("0.01")))

    tax_subtotal = ET.SubElement(tax_total, "cac:TaxSubtotal")
    ET.SubElement(tax_subtotal, "cbc:TaxableAmount", currencyID=currency).text = str(
        total_net.quantize(Decimal("0.01"))
    )
    ET.SubElement(tax_subtotal, "cbc:TaxAmount", currencyID=currency).text = str(
        total_tva.quantize(Decimal("0.01"))
    )
    tax_cat = ET.SubElement(tax_subtotal, "cac:TaxCategory")
    ET.SubElement(tax_cat, "cbc:ID").text = "S"
    ET.SubElement(tax_cat, "cbc:Percent").text = str(int(tva_rate * 100))
    cat_scheme = ET.SubElement(tax_cat, "cac:TaxScheme")
    ET.SubElement(cat_scheme, "cbc:ID").text = "VAT"

    # Monetary totals
    monetary = ET.SubElement(root, "cac:LegalMonetaryTotal")
    ET.SubElement(monetary, "cbc:LineExtensionAmount", currencyID=currency).text = str(
        total_net.quantize(Decimal("0.01"))
    )
    ET.SubElement(monetary, "cbc:TaxExclusiveAmount", currencyID=currency).text = str(
        total_net.quantize(Decimal("0.01"))
    )
    ET.SubElement(monetary, "cbc:TaxInclusiveAmount", currencyID=currency).text = str(
        total_gross.quantize(Decimal("0.01"))
    )
    ET.SubElement(monetary, "cbc:PayableAmount", currencyID=currency).text = str(
        total_gross.quantize(Decimal("0.01"))
    )

    # Invoice lines
    for idx, item in enumerate(line_items, 1):
        qty = Decimal(str(item["quantity"]))
        price = Decimal(str(item["unit_price"]))
        line_net = (qty * price).quantize(Decimal("0.01"))

        line = ET.SubElement(root, "cac:InvoiceLine")
        ET.SubElement(line, "cbc:ID").text = str(idx)
        ET.SubElement(line, "cbc:InvoicedQuantity", unitCode="EA").text = str(qty)
        ET.SubElement(line, "cbc:LineExtensionAmount", currencyID=currency).text = str(line_net)

        l_item = ET.SubElement(line, "cac:Item")
        ET.SubElement(l_item, "cbc:Name").text = item["description"]
        l_tax = ET.SubElement(l_item, "cac:ClassifiedTaxCategory")
        ET.SubElement(l_tax, "cbc:ID").text = "S"
        ET.SubElement(l_tax, "cbc:Percent").text = str(
            int(Decimal(str(item.get("tva_rate", tva_rate))) * 100)
        )
        l_scheme = ET.SubElement(l_tax, "cac:TaxScheme")
        ET.SubElement(l_scheme, "cbc:ID").text = "VAT"

        l_price = ET.SubElement(line, "cac:Price")
        ET.SubElement(l_price, "cbc:PriceAmount", currencyID=currency).text = str(
            price.quantize(Decimal("0.01"))
        )

    return ET.tostring(root, encoding="unicode", xml_declaration=True)
