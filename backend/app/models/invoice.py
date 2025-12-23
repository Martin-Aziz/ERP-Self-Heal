from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    invoice_number: Mapped[str] = mapped_column(String(64), index=True)
    po_number: Mapped[str | None] = mapped_column(String(64), index=True)

    vendor_name: Mapped[str] = mapped_column(String(256), index=True)
    vendor_normalized: Mapped[str] = mapped_column(String(256), index=True)

    currency: Mapped[str] = mapped_column(String(8), default="USD")
    amount: Mapped[float] = mapped_column(Numeric(14, 2))

    invoice_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date)

    status: Mapped[str] = mapped_column(String(32), default="unpaid")  # unpaid|paid
    paid_date: Mapped[date | None] = mapped_column(Date)

    approval_doc_present: Mapped[bool] = mapped_column(default=False)
