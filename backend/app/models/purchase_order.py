from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    vendor_external_id: Mapped[str | None] = mapped_column(String(64), index=True)

    po_number: Mapped[str] = mapped_column(String(64), index=True)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    po_date: Mapped[date | None] = mapped_column(Date)
