from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Account(Base):
    """Chart of Accounts - represents a ledger account (asset, liability, equity, revenue, expense)."""

    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), index=True)
    code: Mapped[str] = mapped_column(String(20))  # e.g. "1000", "2000"
    name: Mapped[str] = mapped_column(String(255))  # e.g. "Cash", "Accounts Receivable"
    account_type: Mapped[str] = mapped_column(String(50))  # asset, liability, equity, revenue, expense
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"))
    balance: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=Decimal("0.00"))
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    organization: Mapped["Organization"] = relationship(back_populates="accounts")
    children: Mapped[list["Account"]] = relationship(back_populates="parent")
    parent: Mapped["Account | None"] = relationship(back_populates="children", remote_side=[id])
