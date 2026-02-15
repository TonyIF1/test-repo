"""Odoo ERP integration for Romanian accounting.

Supports Odoo's XML-RPC API for syncing:
- Chart of accounts (Planul de conturi)
- Invoices / e-Factura
- Journal entries
- Partners (clients/suppliers)
- Products and stock

Compatible with Odoo 16/17 Community and Enterprise editions,
specifically the Romanian localization module (l10n_ro).
"""

import xmlrpc.client
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class OdooConfig:
    url: str  # e.g., "https://mycompany.odoo.com"
    db: str  # database name
    username: str
    password: str  # or API key


class OdooClient:
    """Client for Odoo XML-RPC API integration."""

    def __init__(self, config: OdooConfig):
        self.config = config
        self.uid: int | None = None
        self._common = xmlrpc.client.ServerProxy(f"{config.url}/xmlrpc/2/common")
        self._models = xmlrpc.client.ServerProxy(f"{config.url}/xmlrpc/2/object")

    def authenticate(self) -> int:
        """Authenticate with Odoo and return user ID."""
        self.uid = self._common.authenticate(
            self.config.db, self.config.username, self.config.password, {}
        )
        if not self.uid:
            raise ConnectionError("Odoo authentication failed")
        return self.uid

    def _execute(self, model: str, method: str, *args, **kwargs):
        """Execute an Odoo XML-RPC call."""
        if not self.uid:
            self.authenticate()
        return self._models.execute_kw(
            self.config.db, self.uid, self.config.password,
            model, method, list(args), kwargs
        )

    # ── Chart of Accounts ──

    def get_chart_of_accounts(self) -> list[dict]:
        """Fetch the Romanian chart of accounts from Odoo."""
        return self._execute(
            "account.account", "search_read",
            [["company_id", "!=", False]],
            fields=["code", "name", "account_type", "reconcile", "deprecated"],
        )

    def create_account(self, code: str, name: str, account_type: str) -> int:
        """Create a new account in Odoo's chart of accounts."""
        return self._execute(
            "account.account", "create",
            {"code": code, "name": name, "account_type": account_type},
        )

    # ── Partners (Clients/Suppliers) ──

    def get_partners(self, is_customer: bool = True) -> list[dict]:
        """Fetch partners (clients or suppliers)."""
        domain = [["customer_rank", ">", 0]] if is_customer else [["supplier_rank", ">", 0]]
        return self._execute(
            "res.partner", "search_read",
            domain,
            fields=["name", "vat", "street", "city", "country_id", "email", "phone"],
        )

    def create_partner(self, name: str, vat: str, is_customer: bool = True, **kwargs) -> int:
        """Create a new partner in Odoo."""
        data = {
            "name": name,
            "vat": vat,
            "customer_rank": 1 if is_customer else 0,
            "supplier_rank": 0 if is_customer else 1,
            **kwargs,
        }
        return self._execute("res.partner", "create", data)

    # ── Invoices ──

    def get_invoices(self, invoice_type: str = "out_invoice", limit: int = 100) -> list[dict]:
        """Fetch invoices from Odoo.

        Types: out_invoice (customer), in_invoice (vendor), out_refund, in_refund
        """
        return self._execute(
            "account.move", "search_read",
            [["move_type", "=", invoice_type]],
            fields=[
                "name", "partner_id", "invoice_date", "invoice_date_due",
                "amount_untaxed", "amount_tax", "amount_total", "state",
                "currency_id", "invoice_line_ids",
            ],
            limit=limit,
            order="invoice_date desc",
        )

    def create_invoice(
        self,
        partner_id: int,
        invoice_type: str,
        lines: list[dict],
        invoice_date: str | None = None,
        currency: str = "RON",
    ) -> int:
        """Create an invoice in Odoo.

        lines: list of dicts with keys: name, quantity, price_unit, account_id, tax_ids
        """
        invoice_data = {
            "move_type": invoice_type,
            "partner_id": partner_id,
            "currency_id": self._get_currency_id(currency),
            "invoice_line_ids": [
                (0, 0, line) for line in lines
            ],
        }
        if invoice_date:
            invoice_data["invoice_date"] = invoice_date
        return self._execute("account.move", "create", invoice_data)

    def post_invoice(self, invoice_id: int) -> bool:
        """Confirm/post an invoice in Odoo."""
        self._execute("account.move", "action_post", [invoice_id])
        return True

    # ── Journal Entries ──

    def get_journal_entries(self, limit: int = 100) -> list[dict]:
        """Fetch journal entries from Odoo."""
        return self._execute(
            "account.move", "search_read",
            [["move_type", "=", "entry"]],
            fields=["name", "date", "line_ids", "state", "journal_id"],
            limit=limit,
            order="date desc",
        )

    def create_journal_entry(self, date: str, lines: list[dict], journal_id: int, ref: str = "") -> int:
        """Create a journal entry in Odoo.

        lines: list of dicts with keys: account_id, debit, credit, name
        """
        return self._execute(
            "account.move", "create",
            {
                "move_type": "entry",
                "date": date,
                "ref": ref,
                "journal_id": journal_id,
                "line_ids": [(0, 0, line) for line in lines],
            },
        )

    # ── Romanian Specific ──

    def get_tva_report_data(self, date_from: str, date_to: str) -> list[dict]:
        """Get TVA (VAT) report data for Romanian tax declarations."""
        return self._execute(
            "account.move.line", "search_read",
            [
                ["date", ">=", date_from],
                ["date", "<=", date_to],
                ["tax_line_id", "!=", False],
            ],
            fields=["date", "move_id", "account_id", "debit", "credit", "tax_line_id", "partner_id"],
        )

    # ── Helpers ──

    def _get_currency_id(self, code: str) -> int:
        """Get Odoo currency ID by code (RON, EUR, USD)."""
        result = self._execute(
            "res.currency", "search_read",
            [["name", "=", code]],
            fields=["id"],
            limit=1,
        )
        if result:
            return result[0]["id"]
        raise ValueError(f"Currency {code} not found in Odoo")


def sync_accounts_from_odoo(odoo: OdooClient) -> list[dict]:
    """Pull chart of accounts from Odoo and return in platform format."""
    odoo_accounts = odoo.get_chart_of_accounts()
    return [
        {
            "code": acc["code"],
            "name": acc["name"],
            "account_type": _map_odoo_account_type(acc["account_type"]),
            "is_active": not acc.get("deprecated", False),
        }
        for acc in odoo_accounts
    ]


def _map_odoo_account_type(odoo_type: str) -> str:
    """Map Odoo account types to platform account types."""
    mapping = {
        "asset_receivable": "asset",
        "asset_cash": "asset",
        "asset_current": "asset",
        "asset_non_current": "asset",
        "asset_prepayments": "asset",
        "asset_fixed": "asset",
        "liability_payable": "liability",
        "liability_credit_card": "liability",
        "liability_current": "liability",
        "liability_non_current": "liability",
        "equity": "equity",
        "equity_unaffected": "equity",
        "income": "revenue",
        "income_other": "revenue",
        "expense": "expense",
        "expense_depreciation": "expense",
        "expense_direct_cost": "expense",
        "off_balance": "asset",
    }
    return mapping.get(odoo_type, "asset")
